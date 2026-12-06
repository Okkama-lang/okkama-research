#!/usr/bin/env python3
"""Independent B1 acceptance checks, written without seeing the T1 records."""
from check import compare, iid, invoke, read, write

CONFIG = {
    "revision": "b1", "retry_policy": "single",
    "catalog": [
        {"plan": name, "versions": [{"version": f"v{price}", "effective_day": 0, "unit_price": price}]}
        for name, price in (("basic", 1), ("max", 10**9), ("mid", 2), ("premium", 3))
    ],
}


def line(start, end, plan, price):
    return {"start_day": start, "end_day": end, "plan": plan, "version": f"v{price}",
            "unit_price": price, "numerator": price * (end - start)}


def main():
    commands = [
        write("start_split", "start", subscription_id="split", plan="basic", trial=False),
        write("start_half", "start", subscription_id="half", plan="basic", trial=False),
        write("start_below", "start", subscription_id="below", plan="basic", trial=False),
        write("start_limit", "start", subscription_id="limit", plan="basic", trial=False),
        write("start_trial", "start", subscription_id="trial", plan="basic", trial=True),
        write("cancel_trial", "cancel", subscription_id="trial"),
        write("trial_switch", "switch", subscription_id="trial", plan="missing"),
        write("opening", "switch", subscription_id="limit", plan="max"),
        write("opening_dupe", "switch", subscription_id="limit", plan="missing"),
        write("to15", "advance", day=15),
        write("reject_no_slot", "switch", subscription_id="split", plan="basic"),
        write("pending", "cancel", subscription_id="split"),
        write("split", "switch", subscription_id="split", plan="premium"),
        write("split_replay", "switch", key="split", subscription_id="split", plan="premium"),
        write("split_dupe", "switch", subscription_id="split", plan="missing"),
        write("half", "switch", subscription_id="half", plan="mid"),
        write("to16", "advance", day=16),
        write("below", "switch", subscription_id="below", plan="mid"),
        write("missing_plan", "switch", subscription_id="limit", plan="missing"),
        write("limit_middle", "switch", subscription_id="limit", plan="basic"),
        write("to17", "advance", day=17),
        write("limit_last", "switch", subscription_id="limit", plan="max"),
        read("not_issued", "read_invoice", invoice_id=iid("split", 0)),
        write("to30", "advance", day=30),
        write("ended_switch", "switch", subscription_id="split", plan="missing"),
        write("next_opening", "switch", subscription_id="half", plan="premium"),
        write("late_replay", "switch", key="split", subscription_id="split", plan="premium"),
        read("split_invoice", "read_invoice", invoice_id=iid("split", 0)),
        read("half_invoice", "read_invoice", invoice_id=iid("half", 0)),
        read("below_invoice", "read_invoice", invoice_id=iid("below", 0)),
        read("limit_invoice", "read_invoice", invoice_id=iid("limit", 0)),
        write("collect", "attempt", invoice_id=iid("split", 0), decision="success"),
        write("to60", "advance", day=60),
        read("later_split", "read_invoice", invoice_id=iid("split", 0)),
        read("half_invoices", "list_invoices", subscription_id="half"),
    ]
    outputs = invoke(commands, CONFIG)
    compare([v["step"] for v in outputs], [v["step"] for v in commands])
    r = {v["step"]: v for v in outputs}
    compare(r["split_replay"], r["split"] | {"step": "split_replay"})
    compare(r["late_replay"], r["split"] | {"step": "late_replay"})
    for step, code in {
        "opening_dupe": "already_switched_today", "split_dupe": "already_switched_today",
        "reject_no_slot": "same_plan", "missing_plan": "unknown_plan", "not_issued": "not_found",
        "trial_switch": "invalid_subscription_state", "ended_switch": "invalid_subscription_state",
    }.items():
        compare(r[step], dict(step=step, op=r[step]["op"], events=[], error=code))
    compare(r["split"]["result"]["cancel_pending"], True)
    declarations = {
        "split": (2, [line(0, 15, "basic", 1), line(15, 30, "premium", 3)]),
        "half": (2, [line(0, 15, "basic", 1), line(15, 30, "mid", 2)]),
        "below": (1, [line(0, 16, "basic", 1), line(16, 30, "mid", 2)]),
        "limit": (966_666_667, [line(0, 16, "max", 10**9), line(16, 17, "basic", 1),
                               line(17, 30, "max", 10**9)]),
    }
    for subscription, (amount, lines) in declarations.items():
        compare(r[f"{subscription}_invoice"]["result"], {
            "invoice_id": iid(subscription, 0), "issued_day": 30, "cycle": {"start_day": 0, "end_day": 30},
            "pricing_policy": "invoice_half_up_30_v1", "lines": lines, "amount": amount,
            "state": "collectible", "next_due_day": 30, "attempts": [],
        })
    # These assertions would detect rewritten historical lines on the next opening-day switch.
    compare(r["half_invoices"]["result"][0], r["half_invoice"]["result"])
    compare(r["half_invoices"]["result"][1]["lines"], [line(30, 60, "premium", 3)])
    compare(r["later_split"]["result"], r["split_invoice"]["result"] | {
        "state": "paid", "next_due_day": None,
        "attempts": [{"ordinal": 1, "day": 30, "decision": "success", "next_due_day": None}],
    })
    print(f"independent B1 checks: PASS ({len(outputs)} receipts in edge trace)")


if __name__ == "__main__":
    main()
