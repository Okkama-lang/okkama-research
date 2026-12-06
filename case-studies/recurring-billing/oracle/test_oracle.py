import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from oracle import Invalid, parse, run


def cfg(revision="b0", policy=None, catalog=None):
    if policy is None:
        policy = "single" if revision in ("b0", "b1") else "retry3"
    if catalog is None:
        catalog = [("elm", [(0, "e0", 11)]), ("fir", [(0, "f0", 36)])]
    return dict(revision=revision, retry_policy=policy, catalog=[
        dict(plan=plan, versions=[dict(effective_day=d, version=v, unit_price=p)
                                 for d, v, p in versions])
        for plan, versions in catalog])


class Trace:
    def __init__(self):
        self.items = []

    def op(self, op, *, retry=None, client="writer", **args):
        step = "s" + str(len(self.items))
        item = dict(step=step, op=op, **args)
        if op not in ("read_subscription", "read_invoice", "list_invoices"):
            item.update(client_id=client, key=step if retry is None else retry)
        self.items.append(item)
        return step

    def advance(self, day, **kw):
        return self.op("advance", day=day, **kw)

    def start(self, sub="north", plan="elm", trial=False, **kw):
        return self.op("start", subscription_id=sub, plan=plan, trial=trial, **kw)

    def sub(self, op, sub="north", **kw):
        return self.op(op, subscription_id=sub, **kw)

    def invoice(self, op="read_invoice", sub="north", start=0, **kw):
        return self.op(op, invoice_id=dict(subscription_id=sub, cycle_start_day=start), **kw)

    def output(self, config=None, **kw):
        return {r["step"]: r for r in run(cfg() if config is None else config, self.items, **kw)}


class OracleTests(unittest.TestCase):
    def test_strict_trace_ingress_before_execution(self):
        for raw in ('{"a":1,"a":2}', '{"a":1.0}', '{"a":1e0}', '{"a":NaN}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse(raw)
        t = Trace()
        t.start()
        p = t.advance(30)
        t.invoice("attempt", decision="failure")
        malformed = dict(t.items[1], step=p, day=True)
        choices = [malformed, dict(malformed, day=2),
                   dict(malformed, step="s9", day=-1), dict(malformed, step="s9", day=10_001),
                   dict(malformed, step="S", day=0), dict(malformed, step="s9", day=0, spare=1),
                   dict(malformed, step="s9", day=None)]
        for choice in choices:
            with self.subTest(choice=choice), self.assertRaises(Invalid):
                list(run(cfg("b2"), t.items + [choice],
                         after_failure=lambda *args: self.fail("malformed trace executed")))
        for invalid in [cfg("b2", "single"), cfg("b0", "retry3"),
                        cfg("b0", catalog=[("fir", [(1, "v", 1)])]),
                        cfg("b3", catalog=[("fir", [(0, "v", 1), (2, "v", 2)])]),
                        cfg("b3", catalog=[("fir", [(0, "v", 1)]), ("elm", [(0, "v", 1)])]),
                        cfg("b1", catalog=[("fir", [(0, "v", 1_000_000_001)])])]:
            with self.subTest(invalid=invalid), self.assertRaises(Invalid):
                list(run(invalid, []))

    def test_cli_no_partial_stdout(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.json"
            config.write_text(json.dumps(cfg()), encoding="utf-8")
            cli = [sys.executable, str(Path(__file__).with_name("oracle.py")), str(config)]
            command = '{"step":"p","op":"advance","client_id":"c","key":"k","day":2}\n'
            good = subprocess.run(cli, text=True, input=command, capture_output=True)
            self.assertEqual(good.returncode, 0)
            self.assertEqual(json.loads(good.stdout), dict(step="p", op="advance",
                                                           result=dict(day=2), events=[]))
            bad = subprocess.run(cli, text=True, input=command + command, capture_output=True)
            self.assertEqual((bad.returncode, bad.stdout), (2, ""))

    def test_replay_by_value_and_error_precedence(self):
        t = Trace()
        earlier = t.sub("cancel", retry="lost")
        start = t.start(retry="orig")
        reread_earlier = t.sub("cancel", retry="lost")
        same = t.sub("switch", plan="elm", retry="same")
        switch = t.sub("switch", plan="fir", retry="new")
        switched_today = t.sub("switch", plan="unknown")
        t.advance(1)
        invalid_day = t.sub("switch", plan="unknown")
        duplicate = t.start(plan="unknown")
        replay = t.start(retry="orig")
        conflict = t.sub("cancel", retry="orig")
        replay_again = t.start(retry="orig")
        separate = t.sub("cancel", retry="orig", client="other")
        x = t.output()
        for step, code in [(earlier, "unknown_subscription"), (reread_earlier, "unknown_subscription"),
                           (same, "same_plan"), (invalid_day, "invalid_change_day"),
                           (switched_today, "already_switched_today"), (duplicate, "duplicate_subscription"),
                           (conflict, "key_conflict")]:
            self.assertEqual(x[step]["error"], code)
            self.assertEqual(x[step]["events"], [])
        self.assertEqual(x[switch]["result"]["plan"], "fir")
        self.assertTrue(x[separate]["result"]["cancel_pending"])
        self.assertEqual(x[replay], dict(x[start], step=replay))
        self.assertEqual(x[replay_again], dict(x[start], step=replay_again))

    def test_boundary_order_and_cancelled_trial(self):
        t = Trace()
        t.start("zoe")
        t.start("ada")
        t.advance(25)
        before = t.start("bea", trial=True)
        scheduled = t.sub("cancel", "bea")
        close = t.advance(61)
        read = t.sub("read_subscription", "bea")
        invoices = t.sub("list_invoices", "bea")
        x = t.output()
        self.assertEqual(x[before]["result"]["trial_end_day"], 30)
        self.assertEqual(x[scheduled]["events"][0]["effective_day"], 30)
        self.assertEqual(x[read]["result"], dict(subscription_id="bea", state="ended",
            plan="elm", cancel_pending=False, trial_end_day=None, cycle=None,
            service_end_day_exclusive=30, end_reason="cancelled"))
        self.assertEqual(x[invoices]["result"], [])
        self.assertEqual([(e["day"], e["kind"], e.get("subscription_id",
                           e.get("invoice_id", {}).get("subscription_id"))) for e in x[close]["events"]],
                         [(30, "invoice_issued", "ada"), (30, "cycle_opened", "ada"),
                          (30, "service_ended", "bea"), (30, "invoice_issued", "zoe"),
                          (30, "cycle_opened", "zoe"), (60, "invoice_issued", "ada"),
                          (60, "cycle_opened", "ada"), (60, "invoice_issued", "zoe"),
                          (60, "cycle_opened", "zoe")])

    def test_once_half_up_and_sealed_provenance(self):
        t = Trace()
        t.start()
        t.advance(15)
        t.sub("switch", plan="fir")
        t.advance(30)
        first = t.invoice()
        t.sub("switch", plan="elm")
        t.advance(60)
        second = t.invoice(start=30)
        t.invoice("attempt", decision="failure")
        old = t.invoice()
        x = t.output(cfg("b1"))
        a = x[first]["result"]
        self.assertEqual(a["amount"], 24)
        self.assertEqual(a["lines"], [
            dict(start_day=0, end_day=15, plan="elm", version="e0", unit_price=11, numerator=165),
            dict(start_day=15, end_day=30, plan="fir", version="f0", unit_price=36, numerator=540),
        ])
        self.assertEqual(x[second]["result"]["amount"], 11)
        b = x[old]["result"]
        self.assertEqual((b["amount"], b["lines"], b["state"]), (a["amount"], a["lines"], "exhausted"))

    def test_horizon_priority_and_max_price(self):
        t = Trace()
        t.advance(9_969)
        trial = t.start("probe", trial=True)
        t.start("alpha")
        t.start("zeta")
        t.sub("cancel", "zeta")
        boundary = t.advance(10_000)
        t.invoice("attempt", sub="alpha", start=9_969, decision="failure")
        collect = t.invoice(sub="alpha", start=9_969)
        x = t.output(cfg("b2", catalog=[("elm", [(0, "e0", 1_000_000_000)])]))
        self.assertEqual(x[trial]["error"], "horizon_exceeded")
        self.assertEqual([e.get("reason") for e in x[boundary]["events"]],
                         [None, "horizon", None, "cancelled"])
        inv = x[collect]["result"]
        self.assertEqual((inv["lines"][0]["numerator"], inv["state"], inv["next_due_day"]),
                         (30_000_000_000, "exhausted", None))

    def test_retry_late_not_due_and_replay_after_success(self):
        t = Trace()
        t.start()
        unknown = t.invoice("attempt", decision="failure", retry="early")
        t.advance(37)
        replay_unknown = t.invoice("attempt", decision="failure", retry="early")
        first = t.invoice("attempt", decision="failure", retry="one")
        too_soon = t.invoice("attempt", decision="success", retry="notyet")
        t.advance(42)
        retry_soon = t.invoice("attempt", decision="success", retry="notyet")
        second = t.invoice("attempt", decision="failure")
        t.advance(44)
        paid = t.invoice("attempt", decision="success")
        replay = t.invoice("attempt", decision="failure", retry="one")
        terminal = t.invoice("attempt", decision="success")
        x = t.output(cfg("b2"))
        self.assertEqual(x[unknown]["error"], "unknown_invoice")
        self.assertEqual(x[replay_unknown], dict(x[unknown], step=replay_unknown))
        self.assertEqual(x[too_soon]["error"], "not_due")
        self.assertEqual(x[retry_soon], dict(x[too_soon], step=retry_soon))
        self.assertEqual(x[first]["result"]["next_due_day"], 38)
        self.assertEqual(x[second]["result"]["next_due_day"], 44)
        self.assertEqual(x[paid]["result"]["state"], "paid")
        self.assertEqual(x[replay], dict(x[first], step=replay))
        self.assertEqual(x[terminal]["error"], "terminal_invoice")

    def test_policy_substitution_and_invalid_due(self):
        t = Trace()
        t.start()
        t.advance(33)
        t.invoice("attempt", decision="failure", retry="once")
        t.advance(34)
        second = t.invoice("attempt", decision="failure")
        replay = t.invoice("attempt", decision="failure", retry="once")
        calls = []
        def counted(ordinal, day):
            calls.append((ordinal, day))
            return day + 1 if ordinal == 1 else day
        x = t.output(cfg("b2", "retry2"), after_failure=counted)
        self.assertEqual(calls, [(1, 33), (2, 34)])
        self.assertEqual(x, t.output(cfg("b2", "retry2")))
        self.assertEqual(x[second]["result"]["state"], "exhausted")
        self.assertEqual(x[replay]["result"]["state"], "collectible")
        self.assertEqual(t.output(cfg("b2"))[second]["result"]["next_due_day"], 36)

    def test_catalog_versions_use_actual_boundaries_and_keep_old_prices(self):
        config = cfg("b3", catalog=[("elm", [(0, "e0", 17), (4, "e1", 23),
                                             (23, "e2", 31), (35, "e3", 47)]),
                                    ("fir", [(4, "f1", 41)])])
        t = Trace()
        unavailable = t.start("early", "fir")
        t.start(trial=True)
        jumped = t.advance(65)
        first = t.invoice(start=5)
        second = t.invoice(start=35)
        x = t.output(config)
        self.assertEqual(x[unavailable]["error"], "plan_not_yet_available")
        self.assertEqual([(e["day"], e["version"]) for e in x[jumped]["events"]
                          if e["kind"] == "cycle_opened"], [(5, "e1"), (35, "e3"), (65, "e3")])
        self.assertEqual([x[first]["result"]["amount"], x[second]["result"]["amount"]], [23, 47])

    def test_split_jump_equivalence_and_replayed_clock(self):
        def simulate(targets):
            t = Trace()
            t.start("b", trial=True)
            t.start("a")
            orig = t.advance(3, retry="advance")
            advances = [t.advance(day) for day in targets]
            replay = t.advance(3, retry="advance")
            regression = t.advance(3)
            read = t.sub("list_invoices", "b")
            x = t.output()
            self.assertEqual(x[replay], dict(x[orig], step=replay))
            self.assertEqual(x[regression]["error"], "time_regression")
            return [e for step in advances for e in x[step]["events"]], x[read]["result"]
        self.assertEqual(simulate([100]), simulate([5, 30, 66, 100]))


if __name__ == "__main__":
    unittest.main()
