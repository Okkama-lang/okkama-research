#!/usr/bin/env python3
"""Independent B3 chronology and ingress cases, with no shared B3 fixtures."""
from check import compare, iid, invoke, read, write


def version(id, day, price):
    return {"version": id, "effective_day": day, "unit_price": price}


def plan(id, *versions):
    return {"plan": id, "versions": list(versions)}


CATALOG = [
    plan("base", version("z0", 0, 100), version("m1", 11, 200), version("a2", 31, 300)),
    plan("future", version("z0", 10, 1000), version("a1", 25, 2000)),
    plan("trial", version("z0", 0, 7), version("m1", 8, 11), version("a2", 9, 17)),
]
CONFIG = {"revision": "b3", "retry_policy": "retry3", "catalog": CATALOG}


def line(start, end, plan, id, price):
    return {"start_day": start, "end_day": end, "plan": plan, "version": id,
            "unit_price": price, "numerator": price * (end - start)}


def cycle(start, end):
    return {"start_day": start, "end_day": end}


def terms(id, start, end, amount, lines):
    return {"invoice_id": iid(id, start), "issued_day": end, "cycle": cycle(start, end),
            "pricing_policy": "invoice_half_up_30_v1", "lines": lines, "amount": amount}


def opened(id, day, plan, version, price):
    return {"kind": "cycle_opened", "subscription_id": id, "day": day, "plan": plan,
            "version": version, "unit_price": price, "cycle": cycle(day, day + 30)}


def switched(id, day, old, target, version, price):
    return {"kind": "plan_switched", "subscription_id": id, "day": day, "prior_plan": old,
            "plan": target, "version": version, "unit_price": price}


def chronology():
    commands = [
        write("unavailable_start", "start", subscription_id="z", plan="future", trial=False),
        write("missing_start", "start", subscription_id="z", plan="missing", trial=False),
        write("start", "start", subscription_id="s", plan="base", trial=False),
        write("plain", "start", subscription_id="p", plan="base", trial=False),
        write("unavailable_switch", "switch", subscription_id="s", plan="future"),
        write("to3", "advance", day=3),
        write("trial", "start", subscription_id="t", plan="trial", trial=True),
        write("to10", "advance", day=10),
        write("cache_start", "start", key="unavailable_start", subscription_id="z", plan="future", trial=False),
        write("available_start", "start", subscription_id="z", plan="future", trial=False),
        write("to12", "advance", day=12),
        write("same_after_reprice", "switch", subscription_id="s", plan="base"),
        write("cache_switch", "switch", key="unavailable_switch", subscription_id="s", plan="future"),
        write("fresh_switch", "switch", subscription_id="s", plan="future"),
        write("same_day_no_lookup", "switch", subscription_id="s", plan="missing"),
        write("to20", "advance", day=20),
        write("back", "switch", subscription_id="s", plan="base"),
        write("to25", "advance", day=25),
        write("revisit", "switch", subscription_id="s", plan="future"),
        write("to40", "advance", day=40),
        write("replay_old_price", "switch", key="fresh_switch", subscription_id="s", plan="future"),
        write("replay_old_open", "start", key="start", subscription_id="s", plan="base", trial=False),
        read("old_p", "read_invoice", invoice_id=iid("p", 0)),
        read("old_s", "read_invoice", invoice_id=iid("s", 0)),
        read("old_t", "read_invoice", invoice_id=iid("t", 8)),
        read("old_z", "read_invoice", invoice_id=iid("z", 10)),
        write("first", "attempt", invoice_id=iid("s", 0), decision="failure"),
        write("to75", "advance", day=75),
        write("paid", "attempt", invoice_id=iid("s", 0), decision="success"),
        write("replay_failed", "attempt", key="first", invoice_id=iid("s", 0), decision="failure"),
        read("old_p2", "read_invoice", invoice_id=iid("p", 30)),
        read("old_s2", "read_invoice", invoice_id=iid("s", 30)),
        read("old_t2", "read_invoice", invoice_id=iid("t", 38)),
        read("old_z2", "read_invoice", invoice_id=iid("z", 40)),
    ]
    outputs = invoke(commands, CONFIG)
    compare([v["step"] for v in outputs], [v["step"] for v in commands])
    r = {v["step"]: v for v in outputs}
    for step, code in {
        "unavailable_start": "plan_not_yet_available", "missing_start": "unknown_plan",
        "unavailable_switch": "plan_not_yet_available", "same_after_reprice": "same_plan",
        "same_day_no_lookup": "already_switched_today",
    }.items():
        compare(r[step], dict(step=step, op=r[step]["op"], events=[], error=code))
    for new, old in {
        "cache_start": "unavailable_start", "cache_switch": "unavailable_switch",
        "replay_old_price": "fresh_switch", "replay_old_open": "start", "replay_failed": "first",
    }.items():
        compare(r[new], r[old] | {"step": new})
    compare(r["to10"]["events"], [opened("t", 8, "trial", "m1", 11)])
    compare(r["available_start"]["events"], [opened("z", 10, "future", "z0", 1000)])
    compare(r["fresh_switch"]["events"], [switched("s", 12, "base", "future", "z0", 1000)])
    compare(r["back"]["events"], [switched("s", 20, "future", "base", "m1", 200)])
    compare(r["revisit"]["events"], [switched("s", 25, "base", "future", "a1", 2000)])
    compare([e for e in r["to40"]["events"] if e["kind"] == "cycle_opened"], [
        opened("p", 30, "base", "m1", 200), opened("s", 30, "future", "a1", 2000),
        opened("t", 38, "trial", "a2", 17), opened("z", 40, "future", "a1", 2000),
    ])
    old_s_terms = terms("s", 0, 30, 673, [
        line(0, 12, "base", "z0", 100), line(12, 20, "future", "z0", 1000),
        line(20, 25, "base", "m1", 200), line(25, 30, "future", "a1", 2000),
    ])
    expected = {
        "old_p": terms("p", 0, 30, 100, [line(0, 30, "base", "z0", 100)]),
        "old_s": old_s_terms,
        "old_t": terms("t", 8, 38, 11, [line(8, 38, "trial", "m1", 11)]),
        "old_z": terms("z", 10, 40, 1000, [line(10, 40, "future", "z0", 1000)]),
        "old_p2": terms("p", 30, 60, 200, [line(30, 60, "base", "m1", 200)]),
        "old_s2": terms("s", 30, 60, 2000, [line(30, 60, "future", "a1", 2000)]),
        "old_t2": terms("t", 38, 68, 17, [line(38, 68, "trial", "a2", 17)]),
        "old_z2": terms("z", 40, 70, 2000, [line(40, 70, "future", "a1", 2000)]),
    }
    for key, value in expected.items():
        compare(r[key]["result"], value | {"state": "collectible", "next_due_day": value["issued_day"], "attempts": []})
    first = {"ordinal": 1, "day": 40, "decision": "failure", "next_due_day": 41}
    compare(r["first"]["result"], old_s_terms | {"state": "collectible", "next_due_day": 41, "attempts": [first]})
    compare(r["paid"]["result"], old_s_terms | {"state": "paid", "next_due_day": None, "attempts": [
        first, {"ordinal": 2, "day": 75, "decision": "success", "next_due_day": None},
    ]})
    return len(outputs)


def horizon():
    cfg = CONFIG | {"catalog": [
        plan("base", version("v", 0, 1)), plan("future", version("v", 10000, 2)),
    ]}
    rows = [
        write("go", "advance", day=9970),
        write("known_future", "start", subscription_id="s", plan="future", trial=True),
        write("create", "start", subscription_id="s", plan="base", trial=False),
        write("end", "advance", day=10000),
        write("start_too_late", "start", subscription_id="t", plan="future", trial=False),
        write("old_id", "start", subscription_id="s", plan="missing", trial=True),
    ]
    r = {v["step"]: v for v in invoke(rows, cfg)}
    compare(r["known_future"]["error"], "plan_not_yet_available")
    compare(r["start_too_late"]["error"], "horizon_exceeded")
    compare(r["old_id"]["error"], "duplicate_subscription")
    compare(r["end"]["events"][-1], {"kind": "service_ended", "day": 10000,
                                    "subscription_id": "s", "reason": "horizon"})
    return len(rows)


def ingress():
    bad = [
        [plan("base", version("a", 0, 1), version("a", 1, 2))],
        [plan("base", version("a", 1, 1), version("b", 1, 2))],
        [plan("base", version("a", 1, 1), version("b", 0, 2))],
        [plan("base")],
        [plan("base", version("a", 10001, 1))],
        list(reversed(CATALOG)),
    ]
    configs = [CONFIG | {"catalog": entries} for entries in bad]
    configs += [
        CONFIG | {"revision": "b2"},
        CONFIG | {"revision": "b2", "catalog": [CATALOG[1] | {"versions": [CATALOG[1]["versions"][0]]}]},
        CONFIG | {"retry_policy": "single"},
    ]
    for config in configs:
        invoke([], config, malformed=True)
    return len(configs)


if __name__ == "__main__":
    total = chronology() + horizon()
    print(f"independent B3 controls: PASS ({total} receipts; {ingress()} malformed catalog/config probes)")
