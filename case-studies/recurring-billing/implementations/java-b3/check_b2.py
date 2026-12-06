#!/usr/bin/env python3
"""Independent B2 CLI probes; no staged fixture is generated here."""
from check import compare, iid, invoke, read, write
from check_b1 import CONFIG as B1, line

BASE = B1 | {"revision": "b2"}
INVOICE = iid("s", 0)


def commands():
    def attempt(step, key=None, decision="failure"):
        return write(step, "attempt", key=key, invoice_id=INVOICE, decision=decision)

    return [
        write("start", "start", subscription_id="s", plan="basic", trial=False),
        write("cancel", "cancel", subscription_id="s"),
        attempt("before_issue"),
        write("late_issue", "advance", day=40),
        attempt("first"),
        attempt("early", decision="success"),
        write("second_day", "advance", day=45),
        attempt("early_replay", key="early", decision="success"),
        attempt("second"),
        attempt("second_replay", key="second"),
        attempt("fresh_second"),
        write("third_day", "advance", day=49),
        attempt("third", decision="success"),
        attempt("second_late_replay", key="second"),
        attempt("first_late_replay", key="first"),
        attempt("fresh_terminal", decision="success"),
        attempt("key_conflict", key="second", decision="success"),
        attempt("second_last_replay", key="second"),
        read("read_invoice", "read_invoice", invoice_id=INVOICE),
        read("read_subscription", "read_subscription", subscription_id="s"),
    ]


def single_run(preset):
    trace = commands()
    outputs = invoke(trace, BASE | {"retry_policy": preset})
    compare([v["step"] for v in outputs], [v["step"] for v in trace])
    r = {v["step"]: v for v in outputs}
    longer = preset == "retry3"

    def failure(ordinal, day, due):
        return dict(ordinal=ordinal, day=day, decision="failure", next_due_day=due)

    record1 = failure(1, 40, 41)
    record2 = failure(2, 45, 47 if longer else None)
    record3 = dict(ordinal=3, day=49, decision="success", next_due_day=None)
    terms = dict(invoice_id=INVOICE, issued_day=30, cycle={"start_day": 0, "end_day": 30},
                 pricing_policy="invoice_half_up_30_v1", lines=[line(0, 30, "basic", 1)], amount=1)
    view1 = terms | dict(state="collectible", next_due_day=41, attempts=[record1])
    state2 = "collectible" if longer else "exhausted"
    view2 = terms | dict(state=state2, next_due_day=record2["next_due_day"], attempts=[record1, record2])
    view3 = terms | dict(state="paid", next_due_day=None, attempts=[record1, record2, record3])
    compare(r["first"], dict(step="first", op="attempt", result=view1, events=[
        dict(kind="collection_attempted", day=40, invoice_id=INVOICE, attempt=record1, state="collectible")
    ]))
    compare(r["second"], dict(step="second", op="attempt", result=view2, events=[
        dict(kind="collection_attempted", day=45, invoice_id=INVOICE, attempt=record2, state=state2)
    ]))
    if longer:
        compare(r["third"], dict(step="third", op="attempt", result=view3, events=[
            dict(kind="collection_attempted", day=49, invoice_id=INVOICE, attempt=record3, state="paid")
        ]))
    else:
        compare(r["third"], dict(step="third", op="attempt", error="terminal_invoice", events=[]))
    for step, code in {
        "before_issue": "unknown_invoice", "early": "not_due",
        "fresh_second": "not_due" if longer else "terminal_invoice",
        "fresh_terminal": "terminal_invoice", "key_conflict": "key_conflict",
    }.items():
        compare(r[step], dict(step=step, op="attempt", error=code, events=[]))
    for new, old in {
        "early_replay": "early", "second_replay": "second", "second_late_replay": "second",
        "first_late_replay": "first", "second_last_replay": "second",
    }.items():
        compare(r[new], r[old] | {"step": new})
    compare(r["read_invoice"]["result"], view3 if longer else view2)
    compare(r["read_subscription"]["result"]["service_end_day_exclusive"], 30)
    compare(r["late_issue"]["events"], [
        dict(kind="invoice_issued", day=30, invoice_id=INVOICE, amount=1),
        dict(kind="service_ended", day=30, subscription_id="s", reason="cancelled"),
    ])
    return len(outputs)


if __name__ == "__main__":
    total = sum(single_run(p) for p in ["retry3", "retry2"])
    for config in [BASE | {"retry_policy": "single"}, BASE | {"retry_policy": "missing"},
                   B1 | {"retry_policy": "retry2"}, B1 | {"retry_policy": "retry3"}]:
        invoke([], config, malformed=True)
    no_policy = dict(BASE)
    del no_policy["retry_policy"]
    invoke([], no_policy, malformed=True)
    print(f"independent B2 CLI controls: PASS ({total} receipts; five malformed config probes)")
