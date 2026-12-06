#!/usr/bin/env python3
"""Independent baseline payment state machine (not a candidate implementation)."""
import argparse
from dataclasses import dataclass, field
import json
from pathlib import Path
import sys

# Share transport validation and serialization, not transition or expected data.
from payment_compare import Invalid, dump, read_jsonl, validate_commands


@dataclass
class Payment:
    state: str
    authorized: int
    captured: int = 0
    events: list = field(default_factory=list)

    def view(self, payment):
        return dict(payment=payment, state=self.state, authorized=self.authorized,
                    captured=self.captured, refunded=0)


# State eligibility, not precedence. None is a nonexistent payment.
STEPS = {
    (None, "authorize"): "authorization",
    ("authorized", "capture"): "captured",
    ("authorized", "expire"): "expired",
}
WRITES = {"authorize", "capture", "expire"}


class Ledger:
    def __init__(self):
        self.payments = {}
        self.replays = {}

    def fresh(self, cmd):
        name, op = cmd["payment"], cmd["op"]
        current = self.payments.get(name)
        if current is not None and op == "authorize":
            return {"error": "already_exists"}
        if current is None and op != "authorize":
            return {"error": "unknown_payment"}
        next_state = STEPS.get((None if current is None else current.state, op))
        if next_state is None:
            return {"error": "invalid_state"}
        amount = cmd.get("amount", 0)
        if op in {"authorize", "capture"} and amount <= 0:
            return {"error": "invalid_amount"}
        if op == "capture":
            remaining = current.authorized - current.captured
            if amount > remaining:
                return {"error": "exceeds_remaining"}
            if amount < remaining:
                return {"error": "partial_not_supported"}

        if op == "authorize":
            next_state = "authorized" if cmd["approved"] else "declined"
            current = self.payments[name] = Payment(next_state, amount if cmd["approved"] else 0)
        else:
            current.state = next_state
            if op == "capture":
                current.captured += amount
        current.events.append(dict(key=cmd["key"], kind=next_state, at=cmd["at"], amount=amount))
        result = dict(payment=name, result=next_state)
        if op == "capture":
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
            if not 0 <= payment.captured <= payment.authorized:
                raise Invalid(f"reference {name}: monetary invariant violated")
            if len({event["key"] for event in payment.events}) != len(payment.events):
                raise Invalid(f"reference {name}: duplicated event")
            posted = sum(event["amount"] for event in payment.events if event["kind"] == "captured")
            if posted != payment.captured:
                raise Invalid(f"reference {name}: capture aggregate differs from events")
            states = tuple(event["kind"] for event in payment.events)
            allowed = {
                "authorized": ("authorized",),
                "declined": ("declined",),
                "captured": ("authorized", "captured"),
                "expired": ("authorized", "expired"),
            }
            if states != allowed[payment.state]:
                raise Invalid(f"reference {name}: invalid event progression")

    def step(self, cmd):
        result = self.write(cmd) if cmd["op"] in WRITES else self.read(cmd)
        self.check_invariants()
        return {"step": cmd["step"], **result}


def run(commands):
    validate_commands(commands)
    ledger = Ledger()
    return [ledger.step(cmd) for cmd in commands]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="baseline command JSONL")
    args = parser.parse_args(argv)
    try:
        for response in run(list(read_jsonl(args.input))):
            dump(response)
        return 0
    except (Invalid, OSError, UnicodeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
