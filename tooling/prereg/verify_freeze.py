#!/usr/bin/env python3
"""Check an Okkama Research payment freeze manifest and optional holdout reveal."""

import argparse
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re
import sys
import unicodedata


class FreezeError(ValueError):
    """The manifest, staged inputs, or reveal failed validation."""


SHA256 = re.compile(r"[0-9a-f]{64}")
HOLDOUT_ALGORITHM = "sha256(nonce||bundle)"
ROLE_FIELDS = ("candidate_author", "evaluation_author", "reviewer")
PLACEHOLDER = re.compile(
    r"\b(?:tbd|todo|placeholder|unassigned|unresolved)\b"
    r"|^(?:unknown|none|null|n/a|pending|unset|replace.?me)$",
    re.IGNORECASE,
)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise FreezeError("JSON object contains a duplicate key")
        result[key] = value
    return result


def reject_constant(_text):
    raise FreezeError("manifest must use standard JSON values")


def exact_fields(obj, fields, label):
    if type(obj) is not dict or set(obj) != set(fields):
        raise FreezeError(f"{label} must have exactly the required fields")


def digest_field(value, label):
    if type(value) is not str or SHA256.fullmatch(value) is None or value == "0" * 64:
        raise FreezeError(f"{label} must be a nonzero lowercase SHA-256 digest")
    return value


def fixed_int(value, expected, label):
    if type(value) is not int or value != expected:
        raise FreezeError(f"{label} must equal {expected}")


def relative_path(value, label):
    if (
        type(value) is not str
        or not value
        or value != value.strip()
        or "\\" in value
        or any(unicodedata.category(char).startswith("C") for char in value)
        or PureWindowsPath(value).drive
        or any(piece in ("", ".", "..") for piece in value.split("/"))
    ):
        raise FreezeError(f"{label} must be a normalized relative POSIX file path")
    return value


def role_identifier(value):
    if (
        type(value) is not str
        or not value
        or value != value.strip()
        or any(unicodedata.category(char).startswith("C") for char in value)
        or PLACEHOLDER.search(value)
        or value.startswith(("<", "${{"))
        or value.endswith(">")
    ):
        raise FreezeError("roles must use nonempty, resolved public identifiers")
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def load_manifest(path):
    try:
        with path.open(encoding="utf-8") as source:
            return json.load(
                source, object_pairs_hook=unique_object, parse_constant=reject_constant
            )
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError):
        raise FreezeError("manifest must be readable UTF-8 JSON") from None


def file_hash(path, digest=None):
    if digest is None:
        digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_pinned_file(root, item, label, seen_paths, seen_files):
    exact_fields(item, ("path", "sha256"), label)
    relative = relative_path(item["path"], f"{label}.path")
    expected = digest_field(item["sha256"], f"{label}.sha256")
    if relative in seen_paths:
        raise FreezeError(f"{label} duplicates a pinned path")
    try:
        target = (root / relative).resolve(strict=True)
    except (OSError, RuntimeError, ValueError):
        raise FreezeError(f"{label} pinned file is missing or unreadable") from None
    if root not in target.parents:
        raise FreezeError(f"{label} resolves outside --root")
    try:
        if not target.is_file():
            raise FreezeError(f"{label} must pin a regular file")
        stat = target.stat()
        identity = (stat.st_dev, stat.st_ino)
        if identity in seen_files:
            raise FreezeError(f"{label} aliases another pinned file")
        observed = file_hash(target)
    except OSError:
        raise FreezeError(f"{label} pinned file is unreadable") from None
    if observed != expected:
        raise FreezeError(f"{label} SHA-256 mismatch")
    seen_paths.add(relative)
    seen_files.add(identity)


def verify_reveal(bundle, nonce, packet, commitments):
    if bundle is None and nonce is None and packet is None:
        return
    if bundle is None or nonce is None or packet is None:
        raise FreezeError("--packet, --bundle and --nonce must be supplied together")
    if packet not in commitments:
        raise FreezeError("--packet must select tasks or oracle")
    commitment = commitments[packet]
    try:
        with nonce.open("rb") as source:
            nonce_bytes = source.read(33)
        if len(nonce_bytes) != 32:
            raise FreezeError("nonce file must contain exactly 32 raw bytes")
        observed = file_hash(bundle, hashlib.sha256(nonce_bytes))
    except OSError:
        # Keep reveal input names and contents out of logs.
        raise FreezeError("could not read reveal inputs") from None
    if observed != commitment:
        raise FreezeError("holdout reveal does not match the commitment")


def verify(manifest_path, root, bundle=None, nonce=None, packet=None):
    manifest = load_manifest(manifest_path)
    exact_fields(
        manifest, ("version", "phase", "protocol", "artifacts", "holdout", "roles"),
        "manifest",
    )
    fixed_int(manifest["version"], 1, "version")
    if manifest["phase"] != "frozen":
        raise FreezeError("phase must be frozen; drafts and templates do not qualify")

    holdout = manifest["holdout"]
    exact_fields(
        holdout, ("algorithm", "task_digest", "oracle_digest", "count_h2", "count_h3"),
        "holdout",
    )
    if holdout["algorithm"] != HOLDOUT_ALGORITHM:
        raise FreezeError("holdout.algorithm does not match the v1 commitment scheme")
    commitments = {
        "tasks": digest_field(holdout["task_digest"], "holdout.task_digest"),
        "oracle": digest_field(holdout["oracle_digest"], "holdout.oracle_digest"),
    }
    if commitments["tasks"] == commitments["oracle"]:
        raise FreezeError("task and oracle commitments must be distinct")
    fixed_int(holdout["count_h2"], 6, "holdout.count_h2")
    fixed_int(holdout["count_h3"], 3, "holdout.count_h3")

    roles = manifest["roles"]
    exact_fields(roles, ROLE_FIELDS, "roles")
    if len({role_identifier(roles[key]) for key in ROLE_FIELDS}) != len(ROLE_FIELDS):
        raise FreezeError("roles must have distinct public identifiers")

    artifacts = manifest["artifacts"]
    if type(artifacts) is not list or not artifacts:
        raise FreezeError("artifacts must be a nonempty array")
    try:
        root = root.resolve(strict=True)
    except (OSError, RuntimeError, ValueError):
        raise FreezeError("--root must be an existing directory") from None
    if not root.is_dir():
        raise FreezeError("--root must be an existing directory")
    seen_paths, seen_files = set(), set()
    verify_pinned_file(root, manifest["protocol"], "protocol", seen_paths, seen_files)
    for index, item in enumerate(artifacts):
        verify_pinned_file(root, item, f"artifacts[{index}]", seen_paths, seen_files)
    verify_reveal(bundle, nonce, packet, commitments)
    return len(seen_paths)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--root", required=True, type=Path, help="root of pinned paths")
    parser.add_argument("--packet", choices=("tasks", "oracle"), help="commitment to verify")
    parser.add_argument("--bundle", type=Path, help="optional exact revealed bundle file")
    parser.add_argument("--nonce", type=Path, help="optional corresponding raw nonce file")
    args = parser.parse_args(argv)
    try:
        count = verify(args.manifest, args.root, args.bundle, args.nonce, args.packet)
    except FreezeError as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    reveal = "verified" if args.bundle is not None else "not checked"
    print(f"PASS: {count} pinned files; holdout reveal {reveal}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
