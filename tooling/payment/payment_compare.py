#!/usr/bin/env python3
"""Compare payment JSONL output with hand-authored calibration fixtures."""
import argparse
import json
from pathlib import Path
import re
import sys


class Invalid(ValueError):
    pass


class Mismatch(Invalid):
    pass


N = 10**9
ID = re.compile(r"[a-z0-9_-]+")
WRITES = {
    "authorize": {"payment", "key", "at", "amount", "approved"},
    "capture": {"payment", "key", "at", "amount"},
    "expire": {"payment", "key", "at"},
}
INPUTS = {**WRITES, "summary": {"payment"}, "timeline": {"payment"}, "summaries": set()}
RESULTS = {
    "authorize": {"authorized", "declined"},
    "capture": {"captured"},
    "expire": {"expired"},
}
STATES = {"authorized", "declined", "captured", "expired"}
EVOLVED_STATES = STATES | {"partially_captured", "partially_refunded", "refunded"}
STAGES = ("baseline", "delta1", "delta3")
POLICIES = ("allow-eligible", "per-refund-limit")
REFUND = {"payment", "key", "at", "amount"}
ERRORS = {
    "already_exists", "unknown_payment", "key_conflict", "invalid_state",
    "invalid_amount", "exceeds_remaining", "partial_not_supported",
}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Invalid(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def bad_number(token):
    raise Invalid(f"not an integer JSON token: {token!r}")


def read_jsonl(path):
    with path.open(encoding="utf-8", newline="") as stream:
        for lineno, line in enumerate(stream, 1):
            try:
                yield json.loads(line, object_pairs_hook=unique_object,
                                 parse_float=bad_number, parse_constant=bad_number)
            except (ValueError, RecursionError) as exc:
                raise Invalid(f"{path}:{lineno}: {exc}") from exc


def require(condition, message):
    if not condition:
        raise Invalid(message)


def fields(obj, expected, where):
    require(isinstance(obj, dict), f"{where}: expected an object")
    actual = obj.keys()
    require(actual == expected,
            f"{where}: missing {sorted(expected - actual)}, unexpected {sorted(actual - expected)}")


def ident(value, where):
    require(type(value) is str and ID.fullmatch(value) is not None,
            f"{where}: expected lowercase ASCII identifier")


def token(value, allowed, where):
    require(type(value) is str and value in allowed, f"{where}: invalid value {value!r}")


def integer(value, low, high, where):
    require(type(value) is int and low <= value <= high,
            f"{where}: expected an integer in [{low}, {high}]")


def validate_configuration(stage, policy=None):
    token(stage, STAGES, "stage")
    if stage == "delta3":
        token(policy, POLICIES, "delta3 policy (explicitly required)")
    else:
        require(policy is None, f"{stage}: policy is not selectable")


def configuration_flags(parser):
    parser.add_argument("--stage", choices=STAGES, default="baseline")
    parser.add_argument("--policy", choices=POLICIES)


def validate_input(command, where, stage="baseline"):
    require(isinstance(command, dict), f"{where}: expected an object")
    op = command.get("op")
    inputs = INPUTS if stage == "baseline" else {**INPUTS, "refund": REFUND}
    token(op, inputs, where + ".op")
    fields(command, inputs[op] | {"step", "op"}, where)
    for name in ("step", "payment", "key"):
        if name in command:
            ident(command[name], f"{where}.{name}")
    if op in WRITES or op == "refund":
        integer(command["at"], 0, N, where + ".at")
    if "amount" in command:
        integer(command["amount"], -N, N, where + ".amount")
    if "approved" in command:
        require(type(command["approved"]) is bool, f"{where}.approved: expected a boolean")


def validate_commands(commands, stage="baseline"):
    seen = set()
    for index, command in enumerate(commands, 1):
        where = f"input row {index}"
        validate_input(command, where, stage)
        step = command["step"]
        require(step not in seen, f"{where}: duplicate step {step!r}")
        seen.add(step)


def validate_summary(value, where, stage):
    fields(value, {"payment", "state", "authorized", "captured", "refunded"}, where)
    ident(value["payment"], where + ".payment")
    token(value["state"], STATES if stage == "baseline" else EVOLVED_STATES, where + ".state")
    for name in ("authorized", "captured", "refunded"):
        integer(value[name], 0, N, f"{where}.{name}")
    require(0 <= value["refunded"] <= value["captured"] <= value["authorized"],
            f"{where}: monetary invariant violated")


def validate_event(value, where, stage):
    fields(value, {"key", "kind", "at", "amount"}, where)
    ident(value["key"], where + ".key")
    token(value["kind"], STATES if stage == "baseline" else STATES | {"refunded"}, where + ".kind")
    integer(value["at"], 0, N, where + ".at")
    integer(value["amount"], 0, N, where + ".amount")


def indexed_summaries(items, where, stage):
    require(isinstance(items, list), f"{where}: expected an array")
    index = {}
    for i, item in enumerate(items):
        validate_summary(item, f"{where}[{i}]", stage)
        payment = item["payment"]
        require(payment not in index, f"{where}: duplicate payment {payment!r}")
        index[payment] = item
    return index


def normalized_response(response, command, where, stage="baseline", policy=None):
    require(isinstance(response, dict), f"{where}: expected an object")
    require(response.get("step") == command["step"], f"{where}: expected step {command['step']!r}")
    op = command["op"]
    writes = op in WRITES or op == "refund"
    if "error" in response:
        fields(response, {"step", "error"}, where)
        allowed = ERRORS if writes else {"unknown_payment"} if op != "summaries" else set()
        if stage != "baseline":
            allowed = allowed - {"partial_not_supported"}
        if op == "refund" and policy == "per-refund-limit":
            allowed = allowed | {"policy_denied"}
        token(response["error"], allowed, where + ".error")
    elif writes:
        amount_op = op in {"capture", "refund"}
        keys = {"step", "payment", "result"} | ({"amount"} if amount_op else set())
        fields(response, keys, where)
        require(response["payment"] == command["payment"], f"{where}: payment differs from input")
        token(response["result"], {"refunded"} if op == "refund" else RESULTS[op], where + ".result")
        if amount_op:
            integer(response["amount"], 1, N, where + ".amount")
    else:
        fields(response, {"step", op}, where)
        value = response[op]
        if op == "summary":
            validate_summary(value, where + ".summary", stage)
            require(value["payment"] == command["payment"], f"{where}: payment differs from input")
        elif op == "timeline":
            require(isinstance(value, list), f"{where}.timeline: expected an array")
            for i, event in enumerate(value):
                validate_event(event, f"{where}.timeline[{i}]", stage)
        else:
            return {**response, op: indexed_summaries(value, where + "." + op, stage)}
    return response


def fixtures(path, stage="baseline", policy=None):
    validate_configuration(stage, policy)
    rows = list(read_jsonl(path))
    require(rows, "fixture is empty")
    for i, row in enumerate(rows, 1):
        fields(row, {"in", "out"}, f"fixture row {i}")
    validate_commands([row["in"] for row in rows], stage)
    for i, row in enumerate(rows, 1):
        normalized_response(row["out"], row["in"], f"fixture row {i} output", stage, policy)
    return rows


def compare(rows, actual, stage="baseline", policy=None):
    validate_configuration(stage, policy)
    require(len(actual) == len(rows),
            f"candidate row count: expected {len(rows)}, got {len(actual)}")
    for i, (row, got) in enumerate(zip(rows, actual), 1):
        command = row["in"]
        want = normalized_response(row["out"], command, f"fixture row {i} output", stage, policy)
        got = normalized_response(got, command, f"candidate row {i} ({command['step']})", stage, policy)
        if want != got:
            raise Mismatch(f"step {command['step']}: expected {want!r}, got {got!r}")


def dump(value, stream=None):
    print(json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False),
          file=sys.stdout if stream is None else stream)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    extract = sub.add_parser("input", help="extract input JSONL from paired fixtures")
    extract.add_argument("fixture", type=Path)
    configuration_flags(extract)
    check = sub.add_parser("compare", help="validate saved stdout from a candidate")
    check.add_argument("fixture", type=Path)
    check.add_argument("actual", type=Path)
    configuration_flags(check)
    check.add_argument("--candidate-exit", type=int, required=True,
                       help="saved candidate process exit status; nonzero is not a pass")
    args = parser.parse_args(argv)
    try:
        rows = fixtures(args.fixture, args.stage, args.policy)
        if args.action == "input":
            for row in rows:
                dump(row["in"])
        else:
            require(args.candidate_exit == 0, f"candidate exited with status {args.candidate_exit}")
            compare(rows, list(read_jsonl(args.actual)), args.stage, args.policy)
            print(f"PASS: {len(rows)} response(s)")
        return 0
    except (Invalid, OSError, UnicodeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
