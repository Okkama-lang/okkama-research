#!/usr/bin/env python3
"""Independent B0 probes plus typed fixture comparison; never an oracle."""
import json
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
CONFIG = {
    "revision": "b0", "retry_policy": "single",
    "catalog": [
        {"plan": "basic", "versions": [{"version": "v1", "effective_day": 0, "unit_price": 17}]},
        {"plan": "max", "versions": [{"version": "v2", "effective_day": 0, "unit_price": 10**9}]},
    ],
}


def write(step, op, key=None, client_id="c", **fields):
    return dict(step=step, op=op, client_id=client_id, key=key or step, **fields)


def read(step, op, **fields):
    return dict(step=step, op=op, **fields)


def iid(id, day):
    return {"subscription_id": id, "cycle_start_day": day}


def invoke(commands, config=CONFIG, malformed=False):
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "config.json"
        path.write_text(config if isinstance(config, str) else json.dumps(config), encoding="utf-8")
        data = commands if isinstance(commands, bytes) else "".join(json.dumps(s) + "\n" for s in commands).encode()
        proc = subprocess.run([ROOT / "run", path], input=data, capture_output=True, check=False)
    if malformed:
        assert proc.returncode == 2 and not proc.stdout and b"ingress:" in proc.stderr, proc
        return
    assert proc.returncode == 0, proc.stderr.decode()
    receipts = []
    for i, line in enumerate(proc.stdout.splitlines(), start=1):
        try:
            receipts.append(json.loads(line))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise AssertionError(f"invalid adapter stdout line {i}: {line[:400]!r}; stderr {proc.stderr[:400]!r}") from error
    return receipts


def compare(actual, expected, path="$"):
    if type(actual) is not type(expected):
        raise AssertionError(f"{path}: {type(actual).__name__} != {type(expected).__name__}")
    if isinstance(expected, dict):
        assert actual.keys() == expected.keys(), f"{path}: {actual.keys()} != {expected.keys()}"
        for k, v in expected.items():
            compare(actual[k], v, f"{path}.{k}")
    elif isinstance(expected, list):
        assert len(actual) == len(expected), f"{path}: {len(actual)} != {len(expected)}"
        for i, (a, e) in enumerate(zip(actual, expected)):
            compare(a, e, f"{path}[{i}]")
    else:
        assert actual == expected, f"{path}: {actual!r} != {expected!r}"


def bystep(commands):
    receipts = invoke(commands)
    assert [r["step"] for r in receipts] == [c["step"] for c in commands]
    return {r["step"]: r for r in receipts}


def boundaries():
    commands = [
        write("j1", "advance", day=9970),
        write("za", "start", subscription_id="z", plan="basic", trial=False),
        write("aa", "start", subscription_id="a", plan="basic", trial=False),
        write("badtrial", "start", subscription_id="t", plan="basic", trial=True),
        write("dupe", "start", subscription_id="a", plan="absent", trial=True),
        write("cancelz", "cancel", subscription_id="z"),
        write("nochange", "switch", subscription_id="z", plan="basic"),
        write("permitted", "switch", subscription_id="z", plan="max"),
        write("slot", "switch", subscription_id="z", plan="absent"),
        write("jump", "advance", day=10000),
        write("yes", "attempt", invoice_id=iid("a", 9970), decision="success"),
        write("no", "attempt", invoice_id=iid("z", 9970), decision="failure"),
        write("no_replay", "attempt", key="no", invoice_id=iid("z", 9970), decision="failure"),
        write("no_other_client", "attempt", key="no", client_id="d", invoice_id=iid("z", 9970), decision="failure"),
        write("conflict", "attempt", key="no", invoice_id=iid("z", 9970), decision="success"),
        write("after_conflict", "attempt", key="no", invoice_id=iid("z", 9970), decision="failure"),
        write("regress", "advance", day=9999),
        write("closed_reactivate", "reactivate", subscription_id="z"),
        read("az", "read_subscription", subscription_id="z"),
        read("allz", "list_invoices", subscription_id="z"),
        write("jump_replay", "advance", key="jump", day=10000),
    ]
    r = bystep(commands)
    for step, code in {
        "badtrial": "horizon_exceeded", "dupe": "duplicate_subscription", "nochange": "same_plan",
        "slot": "already_switched_today", "no_other_client": "terminal_invoice", "conflict": "key_conflict",
        "regress": "time_regression", "closed_reactivate": "invalid_subscription_state",
    }.items():
        compare(r[step], dict(step=step, op=r[step]["op"], error=code, events=[]))
    compare(r["jump"]["events"], [
        dict(kind="invoice_issued", day=10000, invoice_id=iid("a", 9970), amount=17),
        dict(kind="service_ended", day=10000, subscription_id="a", reason="horizon"),
        dict(kind="invoice_issued", day=10000, invoice_id=iid("z", 9970), amount=10**9),
        dict(kind="service_ended", day=10000, subscription_id="z", reason="cancelled"),
    ])
    compare(r["az"]["result"], dict(subscription_id="z", state="ended", plan="max", cancel_pending=False,
        trial_end_day=None, cycle=None, service_end_day_exclusive=10000, end_reason="cancelled"))
    record = dict(ordinal=1, day=10000, decision="failure", next_due_day=None)
    compare(r["allz"]["result"], [dict(invoice_id=iid("z", 9970), issued_day=10000,
        cycle=dict(start_day=9970, end_day=10000), pricing_policy="invoice_half_up_30_v1",
        lines=[dict(start_day=9970, end_day=10000, plan="max", version="v2", unit_price=10**9,
                    numerator=30*10**9)],
        amount=10**9, state="exhausted", next_due_day=None, attempts=[record])])
    compare(r["yes"]["result"]["attempts"], [dict(ordinal=1, day=10000, decision="success", next_due_day=None)])
    compare(r["yes"]["result"]["state"], "paid")
    for now, old in [("jump_replay", "jump"), ("no_replay", "no"), ("after_conflict", "no")]:
        compare(r[now], r[old] | {"step": now})


def jumps_and_rejections():
    pre = [
        write("ta", "start", subscription_id="a", plan="basic", trial=True),
        write("tb", "start", subscription_id="b", plan="basic", trial=True),
        write("cb", "cancel", subscription_id="b"),
        write("voidswitch", "switch", subscription_id="a", plan="absent"),
        write("attempt_early", "attempt", invoice_id=iid("a", 5), decision="success"),
        write("ca", "cancel", subscription_id="a"),
        write("ra", "reactivate", subscription_id="a"),
        write("ra_again", "reactivate", subscription_id="a"),
        write("cb_again", "cancel", subscription_id="b"),
    ]
    post = [
        read("a_state", "read_subscription", subscription_id="a"),
        read("b_state", "read_subscription", subscription_id="b"),
        read("a_invoices", "list_invoices", subscription_id="a"),
        read("b_invoices", "list_invoices", subscription_id="b"),
        read("not_found", "read_invoice", invoice_id=iid("b", 0)),
        write("early_replay", "attempt", key="attempt_early", invoice_id=iid("a", 5), decision="success"),
        write("late", "attempt", invoice_id=iid("a", 5), decision="success"),
        write("too_late_switch", "switch", subscription_id="a", plan="absent"),
        write("time_replay", "advance", key="chosen", day=70),
    ]
    jump = bystep(pre + [write("chosen", "advance", day=70)] + post)
    split = bystep(pre + [write("d5", "advance", day=5), write("d35", "advance", day=35),
                         write("d65", "advance", day=65), write("chosen", "advance", day=70)] + post)
    compare(jump["chosen"]["events"], [
        event for s in ["d5", "d35", "d65", "chosen"] for event in split[s]["events"]
    ])
    for step in ["a_state", "b_state", "a_invoices", "b_invoices", "not_found", "early_replay", "late", "too_late_switch"]:
        compare(jump[step], split[step])
    compare(jump["b_invoices"]["result"], [])
    compare(jump["b_state"]["result"]["service_end_day_exclusive"], 5)
    compare(jump["a_state"]["result"]["cycle"], dict(start_day=65, end_day=95))
    compare([v["invoice_id"] for v in jump["a_invoices"]["result"]], [iid("a", 5), iid("a", 35)])
    for step, code in {"voidswitch": "invalid_subscription_state", "ra_again": "nothing_pending",
                       "cb_again": "already_pending", "not_found": "not_found",
                       "early_replay": "unknown_invoice", "too_late_switch": "invalid_change_day"}.items():
        compare(jump[step]["error"], code)
    compare(jump["late"]["result"]["attempts"], [dict(ordinal=1, day=70, decision="success", next_due_day=None)])
    compare(jump["early_replay"], jump["attempt_early"] | {"step": "early_replay"})
    compare(jump["time_replay"], jump["chosen"] | {"step": "time_replay"})


def ingress():
    valid = json.dumps(write("first", "advance", day=1))
    next_line = json.dumps(write("second", "advance", day=2))
    for malformed in [next_line.replace('"day": 2', '"day": 2.0'),
                      next_line.replace('"day": 2', '"day": 2e0'),
                      next_line.replace('"day": 2', '"day": true'),
                      next_line.replace('"day": 2', '"day": 10001'),
                      next_line.replace('"day": 2', '"day": 2, "day": 2'),
                      next_line.replace('"day": 2', '"day": 2, "extra": null'),
                      next_line.replace('"second"', '"first"'),
                      next_line + " {}",
                      "", "\ufffd"]:
        invoke((valid + "\n" + malformed + "\n").encode(), malformed=True)
    invoke((valid + "\n").encode() + b"\xff", malformed=True)
    for bad_config in [CONFIG | {"revision": "b4"}, CONFIG | {"retry_policy": "retry3"},
                       CONFIG | {"catalog": list(reversed(CONFIG["catalog"]))},
                       json.dumps(CONFIG).replace('"unit_price": 17', '"unit_price": 17, "unit_price": 17')]:
        invoke([], config=bad_config, malformed=True)


def fixture(path, revision=None):
    sample = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    pairs = sample["steps"]
    config = sample["config"]
    if revision is not None:
        config = config | {"revision": revision}
    actual = invoke([x["in"] for x in pairs], config)
    compare(actual, [x["out"] for x in pairs])
    print(f"public calibration: {len(actual)} typed receipts, exact keys and ordered arrays")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        boundaries()
        jumps_and_rejections()
        ingress()
        print("independent boundaries/replay, jump-vs-split, and all-or-nothing ingress controls: PASS")
    else:
        fixture(*sys.argv[1:])
