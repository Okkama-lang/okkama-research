"""Hand-golden calibration and deliberately wrong output controls."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import payment_compare as check
import payment_oracle as oracle


HERE = Path(__file__).resolve().parent
G01 = HERE.parents[1] / "case-studies/payment/fixtures/g01-baseline.jsonl"


def invoke(script, *args):
    return subprocess.run([sys.executable, str(HERE / script), *map(str, args)],
                          capture_output=True, text=True, check=False)


class Golden(unittest.TestCase):
    def setUp(self):
        self.rows = check.fixtures(G01)
        self.actual = oracle.run([row["in"] for row in self.rows])

    def test_golden(self):
        self.assertEqual(len(self.rows), 16)
        check.compare(self.rows, self.actual)

    def test_order_and_whitespace_permitted_only_where_specified(self):
        ok = deepcopy(self.actual)
        ok[15]["summaries"].reverse()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "candidate.jsonl"
            path.write_text("\n".join(" " + json.dumps(row, sort_keys=True) + " " for row in ok) + "\n")
            check.compare(self.rows, list(check.read_jsonl(path)))

    def test_wrong_stream_order_and_count(self):
        swapped = self.actual.copy()
        swapped[0], swapped[1] = swapped[1], swapped[0]
        for actual in (swapped, self.actual[:-1], self.actual + self.actual[-1:]):
            with self.subTest(length=len(actual)), self.assertRaises(check.Invalid):
                check.compare(self.rows, actual)

    def test_promised_timeline_order(self):
        for row in (10, 13):
            with self.subTest(row=row), self.assertRaises(check.Invalid):
                wrong = deepcopy(self.actual)
                wrong[row]["timeline"].reverse()
                check.compare(self.rows, wrong)

    def test_missing_or_additional_summaries(self):
        for extra in (False, True):
            with self.subTest(extra=extra), self.assertRaises(check.Invalid):
                wrong = deepcopy(self.actual)
                items = wrong[15]["summaries"]
                if extra:
                    items.append({**items[0], "payment": "p3"})
                else:
                    items.pop()
                check.compare(self.rows, wrong)

    def test_duplicate_summaries_cannot_overwrite_another_entry(self):
        wrong = deepcopy(self.actual)
        wrong[15]["summaries"].append(wrong[15]["summaries"][0].copy())
        with self.assertRaisesRegex(check.Invalid, "duplicate payment"):
            check.compare(self.rows, wrong)

    def test_wrong_aggregate_and_error_precedence(self):
        for row, key, value in [(14, "summary", {"payment": "p1", "state": "expired",
                                                 "authorized": 29, "captured": 0, "refunded": 0}),
                                (8, "error", "invalid_amount"), (9, "error", "invalid_state")]:
            with self.subTest(row=row), self.assertRaises(check.Mismatch):
                wrong = deepcopy(self.actual)
                wrong[row][key] = value
                check.compare(self.rows, wrong)

    def test_rejected_write_cannot_post_and_retry_cannot_double_post(self):
        for event in (self.actual[10]["timeline"][0],
                      {"key": "over", "kind": "captured", "at": 20, "amount": 101}):
            with self.subTest(event=event), self.assertRaises(check.Mismatch):
                wrong = deepcopy(self.actual)
                wrong[10]["timeline"].append(event)
                check.compare(self.rows, wrong)

    def test_raw_floats_duplicate_keys_and_non_json_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "malformed.jsonl"
            for raw in ('{"step":"s01","step":"s02"}', '{"nested":{"amount":1,"amount":2}}',
                        '{"amount":30.0}', '{"amount":NaN}', 'non-json', ''):
                with self.subTest(raw=raw), self.assertRaises(check.Invalid):
                    path.write_text(raw + "\n")
                    list(check.read_jsonl(path))

    def test_strict_schema_no_extra_fields_or_boolean_amount(self):
        for edits in ({"comment": "not part of protocol"}, {"amount": True}):
            with self.subTest(edits=edits), self.assertRaises(check.Invalid):
                wrong = deepcopy(self.actual)
                wrong[5].update(edits)
                check.compare(self.rows, wrong)

    def test_duplicate_step_rejected_before_reference_run(self):
        commands = [self.rows[0]["in"]] * 2
        with self.assertRaisesRegex(check.Invalid, "duplicate step"):
            oracle.run(commands)

    def test_cli_end_to_end_reference_positive_and_process_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            input_path, output_path = Path(tmp) / "input.jsonl", Path(tmp) / "actual.jsonl"
            result = invoke("payment_compare.py", "input", G01)
            self.assertEqual(result.returncode, 0, result.stderr)
            input_path.write_text(result.stdout, encoding="utf-8")
            result = invoke("payment_oracle.py", input_path)
            self.assertEqual(result.returncode, 0, result.stderr)
            output_path.write_text(result.stdout, encoding="utf-8")
            result = invoke("payment_compare.py", "compare", G01, output_path, "--candidate-exit", 0)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, "PASS: 16 response(s)\n")
            result = invoke("payment_compare.py", "compare", G01, output_path, "--candidate-exit", 3)
            self.assertEqual(result.returncode, 1)
            self.assertIn("exited with status 3", result.stderr)
            # Positive data can turn red: perturb one legitimate result in actual stdout.
            wrong = deepcopy(self.actual)
            wrong[9]["error"] = "key_conflict"
            output_path.write_text("".join(json.dumps(row) + "\n" for row in wrong), encoding="utf-8")
            result = invoke("payment_compare.py", "compare", G01, output_path, "--candidate-exit", 0)
            self.assertEqual(result.returncode, 1)
            self.assertIn("step s10", result.stderr)


class Reference(unittest.TestCase):
    def test_declined_partial_and_missing_queries(self):
        cmds = [
            dict(step="a", op="summaries"),
            dict(step="b", op="summary", payment="p"),
            dict(step="c", op="timeline", payment="p"),
            dict(step="d", op="authorize", payment="p", key="auth", at=20, amount=15, approved=False),
            dict(step="e", op="capture", payment="p", key="cap", at=20, amount=15),
            dict(step="f", op="summary", payment="p"),
            dict(step="g", op="timeline", payment="p"),
            dict(step="h", op="authorize", payment="v", key="auth", at=20, amount=10, approved=True),
            dict(step="i", op="capture", payment="v", key="partial", at=20, amount=9),
            dict(step="j", op="authorize", payment="v", key="other", at=20, amount=0, approved=True),
        ]
        self.assertEqual(oracle.run(cmds), [
            {"step": "a", "summaries": []},
            {"step": "b", "error": "unknown_payment"},
            {"step": "c", "error": "unknown_payment"},
            {"step": "d", "payment": "p", "result": "declined"},
            {"step": "e", "error": "invalid_state"},
            {"step": "f", "summary": dict(payment="p", state="declined", authorized=0, captured=0, refunded=0)},
            {"step": "g", "timeline": [dict(key="auth", kind="declined", at=20, amount=15)]},
            {"step": "h", "payment": "v", "result": "authorized"},
            {"step": "i", "error": "partial_not_supported"},
            {"step": "j", "error": "already_exists"},
        ])

    def test_ingress_boundaries_vs_domain(self):
        cmd = dict(step="a", op="authorize", payment="p", key="a", at=0, amount=-10**9, approved=True)
        self.assertEqual(oracle.run([cmd]), [{"step": "a", "error": "invalid_amount"}])
        for edits in ({"amount": -10**9 - 1}, {"at": -1}, {"at": 10**9 + 1},
                      {"approved": 1}, {"payment": "\u00e5"}):
            with self.subTest(edits=edits), self.assertRaises(check.Invalid):
                oracle.run([{**cmd, **edits}])
        self.assertEqual(oracle.run([{**cmd, "amount": 10**9, "at": 10**9}]),
                         [{"step": "a", "payment": "p", "result": "authorized"}])


if __name__ == "__main__":
    unittest.main()
