import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import classify as analyzer


def h2(result, *, control=True, targeted=None, warning=None):
    if result in analyzer.RUN:
        return {
            "control_passed": control, "compile": "accepted", "targeted_reason": targeted,
            "warning": warning, "runtime": result,
        }
    return {
        "control_passed": control, "compile": result, "targeted_reason": targeted,
        "warning": warning, "runtime": None,
    }


def h3(**edits):
    return {
        "refactor_completed": True, "frozen_clients_build": True,
        "frozen_old_oracle_passed": True, "frozen_observation_api_unchanged": True,
        "remediated_clients_build": None,
        "remediated_old_oracle_passed": None, "alternate_frozen_clients_build": None,
        "alternate_old_oracle_passed": None, "remediation_client_edits": 0,
        "remediation_api_edits": 0, "composition_edits": 1, "necessity": "not_required",
        **edits,
    }


def needed_edits(**edits):
    return h3(**{
        "frozen_clients_build": False, "frozen_old_oracle_passed": None,
        "remediated_clients_build": True, "remediated_old_oracle_passed": True,
        "remediation_client_edits": 1, "remediation_api_edits": 0, "necessity": "required",
        **edits,
    })


def static():
    return h2("semantic_rejection", targeted=True)


def report(h_2=(), h_3=()):
    return analyzer.classify({
        "version": 1, "scope": "synthetic_calibration",
        "h2": [{"id": f"h2-{i}", "S": s, "A": a} for i, (s, a) in enumerate(h_2)],
        "h3": [{"id": f"h3-{i}", "cap": c, "projection": p} for i, (c, p) in enumerate(h_3)],
    })


class H2Tests(unittest.TestCase):
    def assert_pair(self, s, a, expected):
        self.assertEqual(report([(s, a)])["h2"]["cases"][0]["category"], expected)

    def test_prevention_versus_earlier_detection_both_directions(self):
        for s, a, expected in (
            (static(), h2("incorrect"), "successor_only_prevention"),
            (static(), h2("dynamic_reject_correct"), "successor_earlier_detection_only"),
            (h2("incorrect"), static(), "ordinary_only_prevention"),
            (h2("dynamic_reject_correct"), static(), "ordinary_earlier_detection_only"),
            (static(), h2("correct"), "one_static_other_correct"),
        ):
            with self.subTest(expected=expected):
                self.assert_pair(s, a, expected)

    def test_counterexample_not_parity(self):
        self.assert_pair(h2("incorrect"), h2("incorrect"), "shared_counterexample")
        self.assert_pair(static(), static(), "targeted_static_parity")
        self.assert_pair(h2("correct"), h2("correct"), "behavior_parity")
        self.assert_pair(h2("dynamic_reject_correct"), h2("dynamic_reject_correct"), "behavior_parity")
        self.assert_pair(h2("dynamic_reject_correct"), h2("incorrect"), "behavior_difference_with_error")

    def test_ineligible_controls_and_mechanisms(self):
        for s in (
            h2("semantic_rejection", control=False, targeted=True),
            h2("semantic_rejection", control=None, targeted=True),
            h2("semantic_rejection", targeted=False),
            h2("semantic_rejection", targeted=None),
            h2("configured_lint_denial"),
            h2("setup_failure"),
            h2(None),
            h2("accepted"),
        ):
            with self.subTest(record=s):
                self.assert_pair(s, h2("incorrect"), "invalid")

    def test_warning_is_not_exclusion(self):
        other = h2("incorrect", warning=True)
        row = report([(h2("correct", warning=True), other)])["h2"]["cases"][0]
        self.assertEqual(row["category"], "behavior_difference_with_error")
        self.assertTrue(row["record"]["A"]["warning"])
        self.assertEqual(row["arm_findings"]["A"], "incorrect")

    def test_impossible_h2_combinations_are_errors(self):
        for row in (
            {**h2("incorrect"), "targeted_reason": True},
            {**static(), "runtime": "incorrect"},
            {**static(), "control_passed": 1},
        ):
            with self.subTest(row=row), self.assertRaises(analyzer.InputError):
                report([(row, static())])


class H3Tests(unittest.TestCase):
    def assert_pair(self, cap, proj, expected):
        self.assertEqual(report(h_3=[(cap, proj)])["h3"]["cases"][0]["category"], expected)

    def test_zero_zero_parity_and_both_advantage_directions(self):
        self.assert_pair(h3(), h3(composition_edits=4), "compatibility_parity")
        self.assert_pair(h3(), needed_edits(), "cap_compatibility_advantage")
        self.assert_pair(needed_edits(), h3(), "projection_compatibility_advantage")
        self.assert_pair(needed_edits(), needed_edits(remediation_client_edits=2), "both_require_edits")

    def test_alternate_legal_no_edit_refactor_blocks_superiority(self):
        alternate = needed_edits(
            necessity="alternate_no_edit", alternate_frozen_clients_build=True,
            alternate_old_oracle_passed=True,
        )
        row = report(h_3=[(h3(), alternate)])["h3"]["cases"][0]
        self.assertEqual(row["category"], "no_advantage_after_reviewed_alternative")
        self.assertFalse(row["record"]["projection"]["frozen_clients_build"])
        self.assertEqual(row["arm_findings"]["projection"], "compatible_via_reviewed_alternative")
        self.assert_pair(h3(), {**alternate, "alternate_old_oracle_passed": False}, "unresolved")

    def test_failure_is_not_zero_edits(self):
        for arm in (
            h3(refactor_completed=False),
            h3(frozen_observation_api_unchanged=False),
            h3(frozen_observation_api_unchanged=None),
            h3(frozen_clients_build=False, frozen_old_oracle_passed=None),
            h3(frozen_old_oracle_passed=False),
            h3(frozen_old_oracle_passed=None),
            h3(remediation_client_edits=None),
            needed_edits(necessity="unresolved"),
            needed_edits(remediated_old_oracle_passed=False),
        ):
            with self.subTest(arm=arm):
                self.assert_pair(h3(), arm, "unresolved")

    def test_impossible_h3_combinations_are_errors(self):
        for arm in (
            h3(frozen_clients_build=False, frozen_old_oracle_passed=True),
            h3(remediated_clients_build=False, remediated_old_oracle_passed=True),
            h3(needed="wrong-key"),
            h3(remediation_client_edits=1),
            h3(remediation_api_edits=-1),
        ):
            with self.subTest(arm=arm), self.assertRaises(analyzer.InputError):
                report(h_3=[(h3(), arm)])


class ReportTests(unittest.TestCase):
    def test_denominators_are_per_track_and_synthetic(self):
        results = report(
            [(static(), h2("incorrect")), (h2("accepted"), static()), (h2("incorrect"), h2("incorrect"))],
            [(h3(), h3()), (h3(), needed_edits(remediated_old_oracle_passed=False))],
        )
        self.assertEqual(results["scope"], "synthetic_calibration")
        self.assertEqual((results["h2"]["planned"], results["h2"]["eligible"], results["h2"]["unmeasured"]), (3, 2, 1))
        self.assertEqual((results["h3"]["planned"], results["h3"]["eligible"], results["h3"]["unmeasured"]), (2, 1, 1))
        self.assertEqual(results["h2"]["counts"], {
            "invalid": 1, "shared_counterexample": 1, "successor_only_prevention": 1,
        })
        self.assertNotIn("score", results)

    def test_duplicate_ids_and_primary_scope_fail(self):
        row = {"id": "test", "S": static(), "A": h2("incorrect")}
        data = {"version": 1, "scope": "synthetic_calibration", "h2": [row, copy.deepcopy(row)], "h3": []}
        with self.assertRaisesRegex(analyzer.InputError, "valid and unique"):
            analyzer.classify(data)
        data["scope"] = "primary"
        with self.assertRaisesRegex(analyzer.InputError, "only synthetic_calibration"):
            analyzer.classify(data)

    def test_cli_executes_end_to_end_and_rejects_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "observations.json"
            command = [sys.executable, str(Path(analyzer.__file__).resolve()), str(path)]
            path.write_text('{"version":1,"scope":"synthetic_calibration","h2":[],"h3":[]}', encoding="utf-8")
            result = subprocess.run(command, capture_output=True, check=False)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout)["h2"]["planned"], 0)
            path.write_text('{"version":1,"version":1}', encoding="utf-8")
            result = subprocess.run(command, capture_output=True, check=False)
            self.assertEqual(result.returncode, 1)
            self.assertIn(b"duplicate key", result.stderr)


if __name__ == "__main__":
    unittest.main()
