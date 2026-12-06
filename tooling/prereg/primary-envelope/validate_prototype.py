#!/usr/bin/env python3
"""Check a proposed F0/F1 release envelope on dummy fixtures only."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

import verify_freeze as freeze


DUMMY_SCOPE = "dummy_production_prototype"
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
ARMS = {"H2": ("S", "A"), "H3": ("cap", "projection")}
ADAPT_CHECKS = ("baseline_binding", "patch_complete", "scope_review")
RELEASE_CHECKS = ("reveal_authorized", "custody_reviewed", "first_outcomes_retained")
CATEGORIES = {
    "H2": {"targeted_semantic_rejection", "wrong_reason", "configured_lint_denial",
           "accepted_correct", "accepted_incorrect", "dynamic_reject_correct", "invalid"},
    "H3": {"compatible", "verified_required_edits", "compatible_via_reviewed_alternative",
           "unresolved", "invalid"},
}


class EnvelopeError(ValueError):
    """The proposed release metadata or a dummy input failed checking."""


def need(condition, reason):
    if not condition:
        raise EnvelopeError(reason)


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def read_regular(path, label):
    try:
        if path.is_file():
            return path.read_bytes()
    except OSError:
        pass
    raise EnvelopeError(f"{label} must be a readable regular file")


def decode(raw, label):
    try:
        return json.loads(
            raw.decode("utf-8"), object_pairs_hook=freeze.unique_object,
            parse_constant=freeze.reject_constant,
        )
    except (ValueError, RecursionError):
        raise EnvelopeError(f"{label} must be readable, strict UTF-8 JSON") from None


def canonical(obj):
    return (
        json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                   allow_nan=False) + "\n"
    ).encode("utf-8")


class Repository:
    def __init__(self, path):
        self.root = path.resolve(strict=True)
        need(self.root.is_dir(), "--root must be an existing directory")

    def pinned(self, ref, label):
        freeze.exact_fields(ref, ("path", "sha256"), label)
        relative = freeze.relative_path(ref["path"], f"{label}.path")
        expected = freeze.digest_field(ref["sha256"], f"{label}.sha256")
        try:
            path = (self.root / relative).resolve(strict=True)
        except (OSError, RuntimeError, ValueError):
            raise EnvelopeError(f"{label} points to a missing/unreadable file") from None
        need(self.root in path.parents, f"{label} points outside --root")
        raw = read_regular(path, label)
        need(digest(raw) == expected, f"{label} byte hash mismatch")
        return path, raw

    def artifacts(self, refs):
        need(type(refs) is list and bool(refs), "F1 requires a nonempty artifacts inventory")
        result, seen = {}, set()
        for index, ref in enumerate(refs):
            path, _ = self.pinned(ref, f"F1 artifact #{index}")
            stat = path.stat()
            identity = (stat.st_dev, stat.st_ino)
            need(identity not in seen and ref["path"] not in result, "duplicate F1 artifact")
            seen.add(identity)
            result[ref["path"]] = ref["sha256"]
        return result


def all_passed(record, checks, label):
    freeze.exact_fields(record, checks, label)
    need(all(record[check] == "passed" for check in checks), f"{label} not all passed")


def declared_review(record, roles, repo, label, artifacts=None):
    freeze.exact_fields(record, ("role", "id", "status", "receipt"), label)
    need(
        record["role"] == "reviewer" and record["id"] == roles["reviewer"]
        and record["status"] == "signed_off",
        f"{label} is not signed-off metadata from the F0 reviewer role",
    )
    repo.pinned(record["receipt"], f"{label} receipt")
    if artifacts is not None:
        in_inventory(record["receipt"], artifacts, f"{label} receipt")


def in_inventory(ref, artifacts, label):
    freeze.exact_fields(ref, ("path", "sha256"), label)
    path = freeze.relative_path(ref["path"], f"{label}.path")
    actual = freeze.digest_field(ref["sha256"], f"{label}.sha256")
    need(path in artifacts and artifacts[path] == actual, f"{label} does not match an F1 artifact")


def inventory(rows, fields, label):
    need(type(rows) is list, f"{label} must be an array")
    result = {}
    for row in rows:
        freeze.exact_fields(row, fields, f"{label} row")
        key, track = row["id"], row["track"]
        need(type(key) is str and ID.fullmatch(key) is not None and key not in result,
             f"{label} has an invalid or duplicate case ID")
        need(type(track) is str and track in ARMS, f"{label} has an unknown case track")
        result[key] = row
    return result


def track_set(rows):
    return {(key, row["track"]) for key, row in rows.items()}


def packet(path, nonce_path, packet_kind, commitment):
    nonce = read_regular(nonce_path, f"{packet_kind} nonce")
    need(len(nonce) == 32, f"{packet_kind} nonce must contain exactly 32 raw bytes")
    raw = read_regular(path, f"{packet_kind} packet")
    need(digest(nonce + raw) == commitment, f"{packet_kind} commitment mismatch")
    data = decode(raw, f"{packet_kind} packet")
    freeze.exact_fields(data, ("version", "scope", "packet", "cases"), f"{packet_kind} packet")
    freeze.fixed_int(data["version"], 1, f"{packet_kind} packet version")
    need(data["scope"] == DUMMY_SCOPE and data["packet"] == packet_kind,
         f"{packet_kind} packet is not the expected dummy packet")
    try:
        exact_bytes = canonical(data)
    except (UnicodeError, RecursionError, ValueError):
        raise EnvelopeError(f"{packet_kind} packet is not canonical UTF-8 JSON") from None
    need(exact_bytes == raw, f"{packet_kind} packet is not canonical UTF-8 JSON")
    return nonce, inventory(data["cases"], ("id", "track"), f"{packet_kind} packet")


def check_judgments(row, roles, repo):
    expected = ARMS[row["track"]]
    freeze.exact_fields(row["arms"], expected, "case evidence arms")
    for arm in expected:
        judgment = row["arms"][arm]
        freeze.exact_fields(judgment, ("classification", "reviewer_id", "evidence"), "case judgment")
        need(judgment["reviewer_id"] == roles["reviewer"], "case judgment reviewer differs from F0")
        label = judgment["classification"]
        need(type(label) is str and label in CATEGORIES[row["track"]], "unknown judgment category")
        refs = judgment["evidence"]
        need(type(refs) is list and bool(refs), "each arm judgment requires hashed evidence")
        seen = set()
        for ref in refs:
            path, _ = repo.pinned(ref, "manual judgment evidence")
            need(path not in seen, "duplicate evidence in one arm judgment")
            seen.add(path)


def validate(envelope_path, root, expected_f0, expected_f1, expected_envelope,
             task_path, task_nonce_path, oracle_path, oracle_nonce_path):
    repo = Repository(root)
    raw = read_regular(envelope_path, "envelope")
    expected = freeze.digest_field(expected_envelope, "trusted envelope hash")
    need(digest(raw) == expected, "envelope does not match the caller-supplied pin")
    envelope = decode(raw, "envelope")
    freeze.exact_fields(
        envelope, ("version", "scope", "status", "f0", "f1", "checks", "review", "cases"),
        "envelope",
    )
    freeze.fixed_int(envelope["version"], 1, "envelope version")
    need(envelope["scope"] == DUMMY_SCOPE and envelope["status"] == "dummy_reveal_authorized",
         "prototype refuses synthetic calibration, real primary records, and unauthorized reveals")

    f0_path, f0_raw = repo.pinned(envelope["f0"], "F0 manifest")
    need(digest(f0_raw) == freeze.digest_field(expected_f0, "trusted F0 hash"),
         "F0 does not match the caller-supplied pin")
    f0 = decode(f0_raw, "F0 manifest")
    freeze.verify(f0_path, repo.root)

    _, f1_raw = repo.pinned(envelope["f1"], "F1 manifest")
    need(digest(f1_raw) == freeze.digest_field(expected_f1, "trusted F1 hash"),
         "F1 does not match the caller-supplied pin")
    f1 = decode(f1_raw, "F1 manifest")
    freeze.exact_fields(
        f1, ("version", "phase", "f0_sha256", "artifacts", "checks", "review", "cases"), "F1",
    )
    freeze.fixed_int(f1["version"], 1, "F1 version")
    need(f1["phase"] == "dummy_adaptation_locked", "F1 is not a locked dummy adaptation")
    need(f1["f0_sha256"] == expected_f0, "F1 references a different F0 manifest")
    all_passed(f1["checks"], ADAPT_CHECKS, "F1 status checks")
    artifacts = repo.artifacts(f1["artifacts"])
    declared_review(f1["review"], f0["roles"], repo, "F1 review", artifacts)
    adaptations = inventory(f1["cases"], ("id", "track", "patches"), "F1 adaptation inventory")
    for row in adaptations.values():
        names = ARMS[row["track"]]
        freeze.exact_fields(row["patches"], names, "adaptation patches")
        for arm in names:
            in_inventory(row["patches"][arm], artifacts, "candidate patch")

    all_passed(envelope["checks"], RELEASE_CHECKS, "release status checks")
    declared_review(envelope["review"], f0["roles"], repo, "release review")
    evidence = inventory(envelope["cases"], ("id", "track", "arms"), "judgment inventory")

    # Open the two dummy reveal packets only after the local freeze pins and
    # declared release authorization have validated. Their formats are proposals.
    holdout = f0["holdout"]
    tn, tasks = packet(task_path, task_nonce_path, "tasks", holdout["task_digest"])
    on, oracles = packet(oracle_path, oracle_nonce_path, "oracle", holdout["oracle_digest"])
    need(tn != on, "task and oracle nonce values must differ")
    counts = {track: sum(row["track"] == track for row in tasks.values()) for track in ARMS}
    need(counts == {"H2": holdout["count_h2"], "H3": holdout["count_h3"]},
         "held-out inventory does not match F0 declared counts")
    expected = track_set(tasks)
    need(all(expected == track_set(rows) for rows in (oracles, adaptations, evidence)),
         "task, oracle, F1 and judgment inventories must match exactly")
    for row in evidence.values():
        check_judgments(row, f0["roles"], repo)
    return counts


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("envelope", type=Path)
    cli.add_argument("--root", required=True, type=Path)
    for pin_name in ("f0", "f1", "envelope"):
        cli.add_argument(f"--pin-{pin_name}", required=True, help="trusted SHA-256 of exact file bytes")
    for name in ("tasks", "task-nonce", "oracle", "oracle-nonce"):
        cli.add_argument(f"--{name}", type=Path, required=True)
    args = cli.parse_args(argv)
    try:
        counts = validate(
            args.envelope, args.root, args.pin_f0, args.pin_f1, args.pin_envelope,
            args.tasks, args.task_nonce, args.oracle, args.oracle_nonce,
        )
    except (EnvelopeError, freeze.FreezeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    except (OSError, RuntimeError, ValueError):
        print("FAIL: invalid repository root or unreadable prototype input", file=sys.stderr)
        return 1
    print(f"DUMMY PASS: {counts['H2']} H2 and {counts['H3']} H3 case IDs; not authorization to score")
    return 0


if __name__ == "__main__":
    sys.exit(main())
