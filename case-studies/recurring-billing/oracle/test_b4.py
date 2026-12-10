"""Independent expected-value assertions for the public B4 oracle fixtures."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from oracle import Invalid, run

CATALOG = [
    dict(plan=plan, versions=[dict(version=name, effective_day=day, unit_price=price)
                             for name, day, price in versions])
    for plan, versions in [
        ("basic", [("b0", 0, 300)]),
        ("future", [("f45", 45, 450)]),
        ("plus", [("p0", 0, 600), ("p60", 60, 900), ("p62", 62, 1200)]),
        ("pro", [("r0", 0, 1500)]),
    ]
]
CONFIG = dict(revision="b4", retry_policy="retry3", catalog=CATALOG)


def cmd(step, op, key=None, sub="a", **args):
    v = dict(step=step, op=op, **args)
    if op not in ("read_invoice", "read_subscription", "list_invoices"):
        v.update(client_id="caller", key=key or step)
    if op in ("start", "switch", "schedule_switch", "cancel", "reactivate",
              "read_subscription", "list_invoices"):
        v["subscription_id"] = sub
    return v


def inv(step, start):
    return cmd(step, "read_invoice", invoice_id=dict(subscription_id="a", cycle_start_day=start))


def base():
    return [
        cmd("start", "start", trial=False, plan="basic"),
        cmd("first", "advance", day=30),
        inv("sealed", 0),
        cmd("mid", "advance", day=40),
    ]


SCHEDULE = [
    cmd("unknown", "schedule_switch", sub="missing", plan="missing"),
    cmd("bad-plan", "schedule_switch", plan="missing"),
    cmd("too-early", "schedule_switch", plan="future"),
    cmd("same", "schedule_switch", plan="basic"),
    cmd("trial-start", "start", sub="trial", trial=True, plan="basic"),
    cmd("trial-bad", "schedule_switch", sub="trial", plan="missing"),
    cmd("scheduled", "schedule_switch", plan="plus"),
    cmd("replay-now", "schedule_switch", key="scheduled", plan="plus"),
    cmd("conflict", "schedule_switch", key="scheduled", plan="missing"),
    cmd("second", "schedule_switch", plan="missing"),
    cmd("read-now", "read_subscription"),
    cmd("time-after-future", "advance", day=47),
    cmd("replay-bad", "schedule_switch", key="too-early", plan="future"),
]
RENEW = [
    cmd("jump", "advance", day=64),
    cmd("read-renewed", "read_subscription"),
    inv("closed", 30),
    inv("still-sealed", 0),
    cmd("replay-after", "schedule_switch", key="scheduled", plan="plus"),
    cmd("switch-away", "switch", plan="pro"),
    cmd("renew-again", "advance", day=90),
    cmd("read-again", "read_subscription"),
]
FIXTURES = {
    "boundary-replay": base() + SCHEDULE + RENEW,
    "b3-no-schedule-control": base() + [*RENEW[:4]],
    "same-day-schedule-then-switch-reactivate": base() + [
        cmd("schedule", "schedule_switch", plan="plus"),
        cmd("immediate", "switch", plan="pro"),
        cmd("cancel", "cancel"),
        cmd("restore", "reactivate"),
        cmd("renew", "advance", day=60),
        inv("closed", 30),
    ],
    "same-day-switch-then-schedule-cancel": base() + [
        cmd("immediate", "switch", plan="pro"),
        cmd("schedule", "schedule_switch", plan="plus"),
        cmd("cancel", "cancel"),
        cmd("renew", "advance", day=60),
        cmd("ended", "schedule_switch", plan="missing"),
    ],
    "horizon-discard": [
        cmd("late", "advance", day=9970),
        cmd("start", "start", trial=False, plan="basic"),
        cmd("schedule", "schedule_switch", plan="plus"),
        cmd("close", "advance", day=10000),
        inv("closed", 9970),
    ],
}


def receipts(name, revision="b4"):
    return list(run(dict(CONFIG, revision=revision), FIXTURES[name]))


def index(rows):
    return {r["step"]: r for r in rows}


class ScheduledSwitchTests(unittest.TestCase):
    def test_no_schedule_parity_and_invoice_invariance(self):
        control = receipts("b3-no-schedule-control", "b3")
        self.assertEqual(control, receipts("b3-no-schedule-control"))
        b3 = index(control)
        b4 = index(receipts("boundary-replay"))
        for step in ("sealed", "closed", "still-sealed"):
            self.assertEqual(b3[step], b4[step])
        self.assertEqual(b4["closed"]["result"]["lines"], [
            dict(plan="basic", version="b0", start_day=30, end_day=60,
                 unit_price=300, numerator=9000)
        ])
        self.assertEqual(b4["closed"]["result"]["state"], "collectible")
        self.assertEqual(b4["closed"]["result"]["amount"], 300)

    def test_boundary_effective_version_single_consumption_and_snapshot(self):
        b4 = index(receipts("boundary-replay"))
        scheduled = b4["scheduled"]
        self.assertEqual(scheduled["result"], b4["read-now"]["result"])
        self.assertEqual(scheduled["result"]["plan"], "basic")
        self.assertEqual(scheduled["events"], [
            dict(kind="plan_switch_scheduled", day=40, subscription_id="a",
                 plan="plus", effective_day=60)
        ])
        events = [e for e in b4["jump"]["events"] if e.get("subscription_id", e.get(
            "invoice_id", {}).get("subscription_id")) == "a"]
        self.assertEqual([e["kind"] for e in events], ["invoice_issued", "cycle_opened"])
        self.assertEqual(events[1], dict(kind="cycle_opened", day=60, subscription_id="a",
                                         plan="plus", version="p60", unit_price=900,
                                         cycle=dict(start_day=60, end_day=90)))
        self.assertEqual(b4["read-renewed"]["result"]["plan"], "plus")
        self.assertEqual(b4["read-again"]["result"]["plan"], "pro")
        for step in ("replay-now", "replay-after"):
            self.assertEqual(b4[step], dict(scheduled, step=step))

    def test_validation_precedence_and_cached_rejection(self):
        b4 = index(receipts("boundary-replay"))
        for step, error in {
            "unknown": "unknown_subscription", "trial-bad": "invalid_subscription_state",
            "bad-plan": "unknown_plan", "too-early": "plan_not_yet_available",
            "replay-bad": "plan_not_yet_available", "same": "same_plan",
            "conflict": "key_conflict", "second": "already_scheduled",
        }.items():
            self.assertEqual(b4[step], dict(step=step, op="schedule_switch", error=error, events=[]))
        self.assertEqual(index(receipts("same-day-switch-then-schedule-cancel"))["ended"]["error"],
                         "invalid_subscription_state")

    def test_same_day_and_cancel_or_horizon(self):
        restored = index(receipts("same-day-schedule-then-switch-reactivate"))
        self.assertEqual(restored["immediate"]["result"]["plan"], "pro")
        self.assertEqual(restored["renew"]["events"][1]["plan"], "plus")
        self.assertEqual(restored["closed"]["result"]["amount"], 1100)
        self.assertEqual([r["plan"] for r in restored["closed"]["result"]["lines"]], ["basic", "pro"])
        cancelled = index(receipts("same-day-switch-then-schedule-cancel"))
        self.assertEqual(cancelled["schedule"]["result"]["plan"], "pro")
        for events, reason in ((cancelled["renew"]["events"], "cancelled"),
                               (index(receipts("horizon-discard"))["close"]["events"], "horizon")):
            self.assertEqual([e["kind"] for e in events], ["invoice_issued", "service_ended"])
            self.assertEqual(events[1]["reason"], reason)

    def test_prior_revision_rejects_new_operation_at_ingress(self):
        flat = deepcopy(CONFIG)
        flat["catalog"] = [dict(plan="basic", versions=CATALOG[0]["versions"])]
        for rev in ("b0", "b1", "b2", "b3"):
            config = dict(flat, revision=rev, retry_policy="single" if rev < "b2" else "retry3")
            with self.subTest(revision=rev), self.assertRaisesRegex(Invalid, "invalid tag"):
                list(run(config, [cmd("invalid", "schedule_switch", plan="basic")]))


def export(directory):
    directory.mkdir(parents=True, exist_ok=True)
    def dump(v):
        return json.dumps(v, sort_keys=True, separators=(",", ":"))
    for name, commands in FIXTURES.items():
        d = directory / name
        d.mkdir(exist_ok=True)
        (d / "config.json").write_text(dump(CONFIG) + "\n")
        (d / "commands.jsonl").write_text("".join(dump(v) + "\n" for v in commands))
        (d / "expected.jsonl").write_text("".join(dump(v) + "\n" for v in receipts(name)))
    d = directory / "b3-no-schedule-control"
    (d / "config-b3.json").write_text(dump(dict(CONFIG, revision="b3")) + "\n")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--export":
        export(Path(sys.argv[2]))
    else:
        unittest.main()
