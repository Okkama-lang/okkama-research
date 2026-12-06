import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import verify_freeze as checker


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


class FreezeVerifierTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        self.base = Path(self.home.name)
        self.root = self.base / "repository"
        self.root.mkdir()
        (self.root / "method").mkdir()
        (self.root / "method" / "protocol.md").write_bytes(b"locked protocol\n")
        (self.root / "source.ok").write_bytes(b"locked source\n")
        self.bundle = self.base / "bundle.json"
        self.nonce = self.base / "nonce.bin"
        self.bundle.write_bytes(b'{"private":"not for the CLI log"}\n')
        self.nonce.write_bytes(bytes(range(32)))
        self.oracle_bundle = self.base / "oracle.json"
        self.oracle_nonce = self.base / "oracle.bin"
        self.oracle_bundle.write_bytes(b'{"oracle":"separately sealed"}\n')
        self.oracle_nonce.write_bytes(bytes(reversed(range(32))))
        self.document = {
            "version": 1,
            "phase": "frozen",
            "protocol": {"path": "method/protocol.md", "sha256": digest(b"locked protocol\n")},
            "artifacts": [{"path": "source.ok", "sha256": digest(b"locked source\n")}],
            "holdout": {
                "algorithm": "sha256(nonce||bundle)",
                "task_digest": digest(self.nonce.read_bytes() + self.bundle.read_bytes()),
                "oracle_digest": digest(self.oracle_nonce.read_bytes() + self.oracle_bundle.read_bytes()),
                "count_h2": 6,
                "count_h3": 3,
            },
            "roles": {
                "candidate_author": "team-platform (human-led)",
                "evaluation_author": "worker-evaluation (AI)",
                "reviewer": "methodologist-01 (human)",
            },
        }
        self.manifest = self.base / "freeze.json"

    def write(self, obj=None):
        self.manifest.write_text(
            json.dumps(self.document if obj is None else obj), encoding="utf-8"
        )
        return self.manifest

    def reject(self, expected, doc=None, **options):
        with self.assertRaisesRegex(checker.FreezeError, expected):
            checker.verify(self.write(doc), self.root, **options)

    def test_valid_pre_reveal_and_after_reveal(self):
        self.assertEqual(checker.verify(self.write(), self.root), 2)
        self.assertEqual(
            checker.verify(self.manifest, self.root, self.bundle, self.nonce, "tasks"), 2
        )

        self.assertEqual(
            checker.verify(self.manifest, self.root, self.oracle_bundle, self.oracle_nonce, "oracle"), 2
        )

    def test_switched_reveals_and_duplicate_commitment(self):
        self.reject("does not match", bundle=self.bundle, nonce=self.nonce, packet="oracle")
        self.reject("does not match", bundle=self.oracle_bundle, nonce=self.oracle_nonce, packet="tasks")
        self.document["holdout"]["oracle_digest"] = self.document["holdout"]["task_digest"]
        self.reject("commitments must be distinct")

    def test_mutated_file(self):
        (self.root / "source.ok").write_bytes(b"different source\n")
        self.reject("artifacts\\[0\\] SHA-256 mismatch")

    def test_missing_file(self):
        (self.root / "source.ok").unlink()
        self.reject("missing or unreadable")

    def test_traversal_and_noncanonical_paths(self):
        for path in ("/tmp/a", "../neighbor", "d/../a", "C:\\file", "C:file", "a//b", "./a", "a/"):
            with self.subTest(path=path):
                bad = copy.deepcopy(self.document)
                bad["artifacts"][0]["path"] = path
                self.reject("normalized relative POSIX file path", bad)

    def test_symlink_escape(self):
        escaped = self.base / "outside.ok"
        escaped.write_bytes(b"locked source\n")
        (self.root / "source.ok").unlink()
        (self.root / "source.ok").symlink_to(escaped)
        self.reject("resolves outside --root")

    def test_duplicate_path_and_alias(self):
        first = self.document["artifacts"][0]
        self.document["artifacts"].append(dict(first))
        self.reject("duplicates a pinned path")
        (self.root / "alias.ok").symlink_to("source.ok")
        self.document["artifacts"][1]["path"] = "alias.ok"
        self.reject("aliases another pinned file")

    def test_bad_nonce_length(self):
        self.nonce.write_bytes(b"x" * 31)
        self.reject("exactly 32 raw bytes", bundle=self.bundle, nonce=self.nonce, packet="tasks")
        self.nonce.write_bytes(b"x" * 33)
        self.reject("exactly 32 raw bytes", bundle=self.bundle, nonce=self.nonce, packet="tasks")

    def test_bad_reveal_digest_and_missing_half(self):
        self.bundle.write_bytes(b"altered holdout")
        self.reject("does not match", bundle=self.bundle, nonce=self.nonce, packet="tasks")
        self.reject("must be supplied together", bundle=self.bundle)
        self.reject("must be supplied together", bundle=self.bundle, nonce=self.nonce)
        self.reject("must be supplied together", nonce=self.nonce, packet="tasks")
        self.reject("must be supplied together", bundle=self.bundle, packet="tasks")
        self.reject("must select tasks or oracle", bundle=self.bundle, nonce=self.nonce, packet="other")

    def test_duplicate_keys_at_multiple_levels(self):
        canonical = json.dumps(self.document)
        for text in (
            canonical.replace('"version": 1', '"version": 1, "version": 1'),
            canonical.replace('"count_h2": 6', '"count_h2": 6, "count_h2": 6'),
        ):
            with self.subTest(text=text):
                self.manifest.write_text(text, encoding="utf-8")
                with self.assertRaisesRegex(checker.FreezeError, "duplicate key"):
                    checker.verify(self.manifest, self.root)

    def test_draft_and_template_fail(self):
        self.document["phase"] = "draft"
        self.reject("drafts and templates")
        self.document["phase"] = "frozen"
        self.document["holdout"]["task_digest"] = "0" * 64
        self.reject("nonzero lowercase SHA-256 digest")

    def test_unknown_and_malformed_fields(self):
        for modify, expected in (
            (lambda d: d.update(extra=True), "exactly the required fields"),
            (lambda d: d["protocol"].update(mode="text"), "exactly the required fields"),
            (lambda d: d.update(version=True), "version must equal 1"),
            (lambda d: d["holdout"].update(count_h3=3.0), "count_h3 must equal 3"),
            (lambda d: d.update(artifacts=[]), "nonempty array"),
            (lambda d: d["roles"].update(reviewer="TBD"), "resolved public identifiers"),
            (lambda d: d["roles"].update(reviewer="<independent-reviewer>"), "resolved public identifiers"),
            (lambda d: d["roles"].update(reviewer=d["roles"]["candidate_author"].upper()), "distinct public identifiers"),
        ):
            with self.subTest(expected=expected):
                bad = copy.deepcopy(self.document)
                modify(bad)
                self.reject(expected, bad)

    def test_cli_no_content_leak(self):
        self.write()
        command = [
            sys.executable, str(Path(checker.__file__).resolve()), str(self.manifest),
            "--root", str(self.root), "--packet", "tasks",
            "--bundle", str(self.bundle), "--nonce", str(self.nonce),
        ]
        ok = subprocess.run(command, capture_output=True, check=False)
        self.assertEqual(ok.returncode, 0)
        self.assertIn(b"reveal verified", ok.stdout)
        self.bundle.write_bytes(b"private literal must not leak")
        failed = subprocess.run(command, capture_output=True, check=False)
        self.assertEqual(failed.returncode, 1)
        self.assertIn(b"does not match", failed.stderr)
        self.assertNotIn(self.bundle.read_bytes(), failed.stderr + failed.stdout)
        self.assertNotIn(self.nonce.read_bytes(), failed.stderr + failed.stdout)


if __name__ == "__main__":
    unittest.main()
