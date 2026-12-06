import copy
import importlib
import json
from pathlib import Path
import tempfile
import unittest

import w1


PUBLIC = Path(__file__).resolve().parents[2] / "tooling/payment"
if not PUBLIC.is_dir():
    PUBLIC = Path(__file__).resolve().parents[1] / "research-payment-oracle/tooling/payment"
COMPARE = w1.shared_tooling(PUBLIC)
ORACLE = importlib.import_module("payment_oracle")


def encoded(rows):
    return b"".join(w1.line(row) for row in rows)


class W1Test(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.fixture = self.root / "fixture"
        self.actual = self.root / "stdout.jsonl"
        self.meta = w1.generate(self.fixture, 23, 12)
        self.commands = list(COMPARE.read_jsonl(self.fixture / "input.jsonl"))
        self.oracle = ORACLE.run(self.commands)

    def verify(self, rows, status=0):
        self.actual.write_bytes(encoded(rows))
        return w1.verify(self.fixture, self.actual, status, COMPARE)

    def test_independent_public_oracle(self):
        result = self.verify(self.oracle)
        self.assertEqual(result["counts"]["posted"], 18)
        self.assertEqual(result["counts"]["payments"], 12)
        self.assertEqual(result["counts"]["exact_replays"], 15)

    def test_reproducibility_and_distinct_seeds(self):
        again = w1.generate(self.root / "again", 23, 12)
        other = w1.generate(self.root / "other", 24, 12)
        self.assertEqual(again, self.meta)
        self.assertNotEqual(other["files_sha256"], self.meta["files_sha256"])
        self.assertEqual(other["counts"], self.meta["counts"])

    def test_unordered_summary_membership_but_no_duplicate_members(self):
        other = copy.deepcopy(self.oracle)
        other[-1]["summaries"].reverse()
        self.assertEqual(self.verify(other)["canonical_output_sha256"],
                         self.meta["canonical_expected_sha256"])
        other[-1]["summaries"][0] = other[-1]["summaries"][1]
        with self.assertRaisesRegex(ValueError, "duplicate payment"):
            self.verify(other)

    def test_detect_lost_or_extra_post(self):
        other = copy.deepcopy(self.oracle)
        line = next(r for r in other if len(r.get("timeline", ())) == 2)
        line["timeline"].pop()
        with self.assertRaisesRegex(ValueError, "typed output disagreement"):
            self.verify(other)
        line["timeline"] *= 2
        with self.assertRaisesRegex(ValueError, "typed output disagreement"):
            self.verify(other)

    def test_detect_wrong_tie_order_and_cached_failure(self):
        other = copy.deepcopy(self.oracle)
        line = next(r for r in other if len(r.get("timeline", ())) == 2)
        line["timeline"].reverse()
        with self.assertRaisesRegex(ValueError, "typed output disagreement"):
            self.verify(other)
        other = copy.deepcopy(self.oracle)
        position = next(i for i, (cmd, exp) in enumerate(zip(self.commands, other))
                        if cmd.get("key") == "early-capture" and
                        exp.get("error") == "unknown_payment")
        other[position]["error"] = "invalid_state"
        with self.assertRaisesRegex(ValueError, "typed output disagreement"):
            self.verify(other)

    def test_reordered_or_missing_lines_and_nonzero_status(self):
        with self.assertRaisesRegex(ValueError, "row count"):
            self.verify(self.oracle[:-1])
        with self.assertRaisesRegex(ValueError, "expected step"):
            self.verify(list(reversed(self.oracle)))
        with self.assertRaisesRegex(ValueError, "process exit 1"):
            self.verify(self.oracle, 1)

    def test_refuse_mutated_input_manifest_and_expected_as_actual(self):
        with self.assertRaisesRegex(ValueError, "not fixture data"):
            w1.verify(self.fixture, self.fixture / "expected.jsonl", 0, COMPARE)
        f = self.fixture / "manifest.json"
        m = copy.deepcopy(self.meta)
        m["counts"]["posted"] = 0
        f.write_bytes(w1.line(m))
        with self.assertRaisesRegex(ValueError, "observed effects"):
            self.verify(self.oracle)
        f.write_bytes(w1.line(self.meta))
        with (self.fixture / "input.jsonl").open("ab") as stream:
            stream.write(b"\n")
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            self.verify(self.oracle)

    def test_strict_json(self):
        data = encoded(self.oracle)
        # Inject a duplicate at the first key for a stable test across seeds.
        self.actual.write_bytes(b'{"a":1,"a":2,' + data[1:])
        with self.assertRaisesRegex(ValueError, "duplicate JSON field"):
            w1.verify(self.fixture, self.actual, 0, COMPARE)


if __name__ == "__main__":
    unittest.main()
