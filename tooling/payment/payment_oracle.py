#!/usr/bin/env python3
"""Independent baseline payment state machine (not a candidate implementation)."""
import argparse
from dataclasses import dataclass, field
from pathlib import Path
import sys

# Share transport validation and serialization, not transition or expected data.
from payment_compare import (Invalid, configuration_flags, dump, read_jsonl,
                             validate_commands, validate_configuration)


@dataclass
class Payment:
    state: str
    authorized: int
    captured: int = 0
    refunded: int = 0
    events: list = field(default_factory=list)

    def view(self, payment):
        return dict(payment=payment, state=self.state, authorized=self.authorized,
                    captured=self.captured, refunded=self.refunded)


# State eligibility, not precedence. None is a nonexistent payment.
STEPS = {
    (None, "authorize"): "authorization",
    ("authorized", "capture"): "captured",
    ("authorized", "expire"): "expired",
}
EVOLVED_STEPS = {
    **STEPS,
    ("partially_captured", "capture"): "captured",
    ("captured", "refund"): "refunded",
    ("partially_refunded", "refund"): "refunded",
}
WRITES = {"authorize", "capture", "expire", "refund"}


class Ledger:
    def __init__(self, stage="baseline", policy=None, policy_probe=None):
        validate_configuration(stage, policy)
        self.stage, self.policy = stage, policy
        self.policy_probe = policy_probe
        self.payments = {}
        self.replays = {}

    def fresh(self, cmd):
        name, op = cmd["payment"], cmd["op"]
        current = self.payments.get(name)
        if current is not None and op == "authorize":
            return {"error": "already_exists"}
        if current is None and op != "authorize":
            return {"error": "unknown_payment"}
        table = STEPS if self.stage == "baseline" else EVOLVED_STEPS
        next_state = table.get((None if current is None else current.state, op))
        if next_state is None:
            return {"error": "invalid_state"}
        amount = cmd.get("amount", 0)
        amount_op = op in {"capture", "refund"}
        if (op == "authorize" or amount_op) and amount <= 0:
            return {"error": "invalid_amount"}
        if amount_op:
            remaining = (current.authorized - current.captured if op == "capture"
                         else current.captured - current.refunded)
            if amount > remaining:
                return {"error": "exceeds_remaining"}
            if op == "capture" and self.stage == "baseline" and amount < remaining:
                return {"error": "partial_not_supported"}
            if op == "refund":
                if self.policy_probe is not None:
                    self.policy_probe(amount)
                if self.policy == "per-refund-limit" and amount > 30:
                    return {"error": "policy_denied"}

        if op == "authorize":
            next_state = "authorized" if cmd["approved"] else "declined"
            current = self.payments[name] = Payment(next_state, amount if cmd["approved"] else 0)
        elif op == "capture":
            current.captured += amount
            current.state = "captured" if current.captured == current.authorized else "partially_captured"
        elif op == "refund":
            current.refunded += amount
            current.state = "refunded" if current.refunded == current.captured else "partially_refunded"
        else:
            current.state = next_state
        current.events.append(dict(key=cmd["key"], kind=next_state, at=cmd["at"], amount=amount))
        result = dict(payment=name, result=next_state)
        if amount_op:
            result["amount"] = amount
        return result

    def write(self, cmd):
        identity = (cmd["payment"], cmd["key"])
        payload = tuple(sorted((k, v) for k, v in cmd.items() if k != "step"))
        if identity in self.replays:
            original, outcome = self.replays[identity]
            return outcome if original == payload else {"error": "key_conflict"}
        outcome = self.fresh(cmd)
        self.replays[identity] = (payload, outcome)
        return outcome

    def read(self, cmd):
        op = cmd["op"]
        if op == "summaries":
            return {op: [value.view(key) for key, value in self.payments.items()]}
        name = cmd["payment"]
        payment = self.payments.get(name)
        if payment is None:
            return {"error": "unknown_payment"}
        if op == "summary":
            return {op: payment.view(name)}
        return {op: sorted(payment.events, key=lambda event: (event["at"], event["key"]))}

    def check_invariants(self):
        # Full scan intentionally measures nothing about candidate runtime cost.
        for name, payment in self.payments.items():
            if not 0 <= payment.refunded <= payment.captured <= payment.authorized:
                raise Invalid(f"reference {name}: monetary invariant violated")
            events = payment.events
            if len({event["key"] for event in events}) != len(events):
                raise Invalid(f"reference {name}: duplicated event")
            recorded = lambda kind: sum(event["amount"] for event in events if event["kind"] == kind)
            if recorded("captured") != payment.captured or recorded("refunded") != payment.refunded:
                raise Invalid(f"reference {name}: movement aggregate differs from events")
            kinds = [e["kind"] for e in events]
            if kinds == ["declined"]:
                state = "declined"
            elif kinds == ["authorized", "expired"]:
                state = "expired"
            elif kinds[:1] != ["authorized"] or kinds[1:] != sorted(kinds[1:]) or any(
                    kind not in {"captured", "refunded"} for kind in kinds[1:]):
                raise Invalid(f"reference {name}: invalid event progression")
            elif payment.refunded:
                if payment.captured != payment.authorized:
                    raise Invalid(f"reference {name}: refund before full capture")
                state = "refunded" if payment.refunded == payment.captured else "partially_refunded"
            elif payment.captured:
                state = "captured" if payment.captured == payment.authorized else "partially_captured"
            else:
                state = "authorized"
            if state != payment.state:
                raise Invalid(f"reference {name}: state contradicts movements")

    def step(self, cmd):
        result = self.write(cmd) if cmd["op"] in WRITES else self.read(cmd)
        self.check_invariants()
        return {"step": cmd["step"], **result}


def run(commands, stage="baseline", policy=None, policy_probe=None):
    ledger = Ledger(stage, policy, policy_probe)
    validate_commands(commands, stage)
    return [ledger.step(cmd) for cmd in commands]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="command JSONL")
    configuration_flags(parser)
    args = parser.parse_args(argv)
    try:
        for response in run(list(read_jsonl(args.input)), args.stage, args.policy):
            dump(response)
        return 0
    except (Invalid, OSError, UnicodeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
