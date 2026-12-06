import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import validate_prototype as prototype
import verify_freeze as freeze


class PrototypeFixture(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.env_path = self.root / "envelope.json"
        self.task_path = self.root / "tasks.json"
        self.oracle_path = self.root / "oracle.json"
        self.tnonce = self.root / "task.nonce"
        self.ononce = self.root / "oracle.nonce"
        self.tnonce.write_bytes(b"t" * 32)
        self.ononce.write_bytes(b"o" * 32)
        self.ids = [{"id": f"dummy-{track}-{i}", "track": track}
                    for track, n in (("H2", 6), ("H3", 3)) for i in range(n)]
        self.roles = {"candidate_author": "Dummy candidate author (AI)",
                      "evaluation_author": "Dummy evaluation author (AI)",
                      "reviewer": "Dummy reviewer (AI)"}
        self.tasks = {"version": 1, "scope": prototype.DUMMY_SCOPE, "packet": "tasks",
                      "cases": copy.deepcopy(self.ids)}
        self.oracle = {**copy.deepcopy(self.tasks), "packet": "oracle"}
        self.f0 = {
            "version": 1, "phase": "frozen", "roles": self.roles,
            "protocol": self.put("protocol.md", b"Dummy protocol"),
            "artifacts": [self.put("candidate.ok", b"Dummy baseline")],
            "holdout": {"algorithm": freeze.HOLDOUT_ALGORITHM,
                        "count_h2": 6, "count_h3": 3},
        }

        self.f1 = {
            "version": 1, "phase": "dummy_adaptation_locked",
            "checks": dict.fromkeys(prototype.ADAPT_CHECKS, "passed"),
            "review": self.review("review-f1.md"),
            "artifacts": [], "cases": [],
        }
        self.f1["artifacts"].append(self.f1["review"]["receipt"])
        self.env = {
            "version": 1, "scope": prototype.DUMMY_SCOPE, "status": "dummy_reveal_authorized",
            "checks": dict.fromkeys(prototype.RELEASE_CHECKS, "passed"),
            "review": self.review("review-release.md"), "cases": [],
        }
        for item in self.ids:
            patches, judgments = {}, {}
            for arm in prototype.ARMS[item["track"]]:
                name = item["id"] + "-" + arm
                patches[arm] = self.put(f"{name}.patch", f"Dummy patch {name}".encode())
                self.f1["artifacts"].append(patches[arm])
                judgments[arm] = {
                    "classification": "accepted_correct" if item["track"] == "H2" else "compatible",
                    "reviewer_id": self.roles["reviewer"],
                    "evidence": [self.put(f"{name}.out", f"Dummy evidence {name}".encode())],
                }
            self.f1["cases"].append({**item, "patches": patches})
            self.env["cases"].append({**item, "arms": judgments})

    def put(self, name, data):
        (self.root / name).write_bytes(data)
        return {"path": name, "sha256": prototype.digest(data)}

    def review(self, file):
        return {"role": "reviewer", "id": self.roles["reviewer"], "status": "signed_off",
                "receipt": self.put(file, b"Dummy reviewer receipt")}

    def write(self, *, match_f0=True, packets=None):
        pair = packets or (prototype.canonical(self.tasks), prototype.canonical(self.oracle))
        self.task_path.write_bytes(pair[0])
        self.oracle_path.write_bytes(pair[1])
        for kind, raw, nonce in zip(("task", "oracle"), pair, (self.tnonce, self.ononce)):
            self.f0["holdout"][f"{kind}_digest"] = prototype.digest(nonce.read_bytes() + raw)
        self.env["f0"] = self.put("f0.json", prototype.canonical(self.f0))
        if match_f0:
            self.f1["f0_sha256"] = self.env["f0"]["sha256"]
        self.env["f1"] = self.put("f1.json", prototype.canonical(self.f1))
        self.env_pin = self.put(self.env_path.name, prototype.canonical(self.env))["sha256"]
        self.f0_pin = self.env["f0"]["sha256"]
        self.f1_pin = self.env["f1"]["sha256"]

    def validate(self):
        return prototype.validate(self.env_path, self.root, self.f0_pin, self.f1_pin, self.env_pin,
                                  self.task_path, self.tnonce, self.oracle_path, self.ononce)

    def rejected(self, label):
        with self.assertRaisesRegex((prototype.EnvelopeError, freeze.FreezeError), label):
            self.validate()

    def test_dummy_end_to_end_and_independent_trusted_pins(self):
        self.write()
        self.assertEqual(self.validate(), {"H2": 6, "H3": 3})
        self.f0_pin = hashlib.sha256(b"not that F0").hexdigest()
        self.rejected("caller-supplied pin")
        self.write()
        self.f1_pin = hashlib.sha256(b"not that F1").hexdigest()
        self.rejected("caller-supplied pin")
        self.write()
        self.env_pin = hashlib.sha256(b"not that envelope").hexdigest()
        self.rejected("caller-supplied pin")

    def test_f1_must_reference_f0(self):
        self.f1["f0_sha256"] = hashlib.sha256(b"different frozen experiment").hexdigest()
        self.write(match_f0=False)
        self.rejected("references a different F0")

    def test_f0_file_mutation_even_if_envelope_unchanged(self):
        self.write()
        path = self.root / "f0.json"
        path.write_bytes(path.read_bytes() + b"\n")
        self.rejected("F0 manifest byte hash mismatch")

    def test_f1_artifact_mutation_and_wrong_candidate_id(self):
        ref = self.f1["cases"][0]["patches"]["S"]
        self.write()
        path = self.root / ref["path"]
        original = path.read_bytes()
        path.write_bytes(b"tampered patch")
        self.rejected("F1 artifact.*byte hash mismatch")
        path.write_bytes(original)
        self.f1["cases"][0]["patches"]["S"] = {**ref, "sha256": prototype.digest(b"wrong patch ID")}
        self.write()
        self.rejected("candidate patch does not match an F1 artifact")

    def test_duplicate_f1_artifact_and_missing_patch_arm(self):
        self.f1["artifacts"].append(self.f1["artifacts"][0])
        self.write()
        self.rejected("duplicate F1 artifact")
        self.f1["artifacts"].pop()
        del self.f1["cases"][0]["patches"]["S"]
        self.write()
        self.rejected("adaptation patches must have exactly the required fields")

    def test_independent_reveals_and_canonical_bytes(self):
        self.write()
        self.task_path.write_bytes(self.task_path.read_bytes() + b" ")
        self.rejected("tasks commitment mismatch")
        self.write()
        self.oracle_path.write_bytes(self.oracle_path.read_bytes() + b" ")
        self.rejected("oracle commitment mismatch")
        self.write(packets=(json.dumps(self.tasks).encode(), prototype.canonical(self.oracle)))
        self.rejected("tasks packet is not canonical")
        self.write()
        self.ononce.write_bytes(b"short")
        self.rejected("exactly 32 raw bytes")
        self.ononce.write_bytes(self.tnonce.read_bytes())
        self.write()
        self.rejected("nonce values must differ")

    def test_duplicate_ids_at_every_stage(self):
        for rows in (self.tasks["cases"], self.oracle["cases"], self.f1["cases"], self.env["cases"]):
            with self.subTest(field=rows[0].keys()):
                rows.append(copy.deepcopy(rows[0]))
                self.write()
                self.rejected("invalid or duplicate case ID")
                rows.pop()

    def test_missing_and_mislabeled_rows(self):
        self.env["cases"].pop()
        self.write()
        self.rejected("inventories must match exactly")
        self.env["cases"].append({**self.ids[-1], "track": "H2", "arms": {}})
        self.write()
        self.rejected("inventories must match exactly")

    def test_holdout_counts(self):
        self.tasks["cases"].pop()
        self.write()
        self.rejected("does not match F0 declared counts")

    def test_pending_checks_and_wrong_reviewer(self):
        self.f1["checks"]["scope_review"] = "pending"
        self.write()
        self.rejected("F1 status checks not all passed")
        self.f1["checks"]["scope_review"] = "passed"
        self.env["checks"]["reveal_authorized"] = "pending"
        self.write()
        # The nonexistent packets must not be opened if authorization is pending.
        self.task_path.unlink()
        self.oracle_path.unlink()
        self.rejected("release status checks not all passed")
        self.env["checks"]["reveal_authorized"] = "passed"
        self.env["review"]["id"] = self.roles["candidate_author"]
        self.write()
        self.rejected("not signed-off metadata from the F0 reviewer role")

    def test_hashed_manual_judgments_required(self):
        arm = self.env["cases"][0]["arms"]["S"]
        ref = arm["evidence"][0]
        self.write()
        path = self.root / ref["path"]
        path.write_bytes(b"modified evidence")
        self.rejected("manual judgment evidence byte hash mismatch")
        arm["evidence"] = []
        self.write()
        self.rejected("requires hashed evidence")
        arm["evidence"] = [ref]
        arm["reviewer_id"] = "different reviewer"
        self.write()
        self.rejected("reviewer differs from F0")

    def test_prototype_only_rejects_calibration_and_real_scope(self):
        for scope in ("synthetic_calibration", "primary"):
            self.env["scope"] = scope
            self.write()
            self.task_path.unlink()
            self.rejected("refuses synthetic calibration, real primary records")

    def test_path_escape_in_manual_evidence(self):
        self.env["cases"][0]["arms"]["S"]["evidence"][0]["path"] = "../outside"
        self.write()
        self.rejected("normalized relative POSIX file path")

    def test_cli_never_outputs_nonce_or_packet(self):
        self.write()
        cli = [
            sys.executable, str(Path(prototype.__file__).resolve()), str(self.env_path),
            "--root", str(self.root), "--pin-f0", self.f0_pin, "--pin-f1", self.f1_pin,
            "--pin-envelope", self.env_pin, "--tasks", str(self.task_path),
            "--task-nonce", str(self.tnonce), "--oracle", str(self.oracle_path),
            "--oracle-nonce", str(self.ononce),
        ]
        ok = subprocess.run(cli, capture_output=True, check=False)
        self.assertEqual(ok.returncode, 0)
        self.assertIn(b"not authorization to score", ok.stdout)
        self.task_path.write_bytes(b"do not print this dummy packet")
        denied = subprocess.run(cli, capture_output=True, check=False)
        self.assertEqual(denied.returncode, 1)
        self.assertNotIn(self.task_path.read_bytes(), denied.stdout + denied.stderr)
        self.assertNotIn(self.tnonce.read_bytes(), denied.stdout + denied.stderr)


if __name__ == "__main__":
    unittest.main()
