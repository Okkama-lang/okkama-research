#!/usr/bin/env python3
"""Recount B4/B3 mapped implementation files with the pinned G01 scanner."""
import argparse
import difflib
import hashlib
import importlib
import json
from pathlib import Path
import re
import sys

PREFIX = Path("case-studies/recurring-billing/implementations")
SCANNER = Path("tooling/payment/domain-count-g01")
OKKAMA_FILES = ("catalog.ok", "collection.ok", "domain.ok", "ledger.ok", "main.ok", "wire.ok")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def sources(a, lang, name):
    return [(root / PREFIX / (lang + "-" + stage) / name).read_bytes()
            for root, stage in ((a.b3, "b3"), (a.b4, "b4"))]


def counts(scan, old, new):
    old_tokens, new_tokens = [[(t, v) for _, t, v in scan(s)] for s in (old, new)]
    removed = added = 0
    for tag, i, j, k, l in difflib.SequenceMatcher(
        None, old_tokens, new_tokens, autojunk=False,
    ).get_opcodes():
        if tag != "equal":
            removed += j - i
            added += l - k
    assert len(old_tokens) - removed + added == len(new_tokens)
    return dict(before=len(old_tokens), after=len(new_tokens), added=added,
                removed=removed, net=added - removed)


def inspect_layout(scan, source):
    # Prepending ASCII blanks to nonempty lines, while leaving
    # blank lines intact, preserves separators, line breaks, and token order.
    # Exact token comparison also rejects accidentally altered literal payloads.
    adjusted = "".join("   " + line if line.strip() else line
                       for line in source.splitlines(keepends=True))
    assert source != adjusted
    assert list(scan(source)) == list(scan(adjusted))


def split_wire(source):
    matches = list(re.finditer(r"(?m)^ +static final class Wire \{", source))
    if len(matches) != 1:
        raise ValueError("expected exactly one Java Wire boundary")
    offset = matches[0].start()
    return source[:offset], source[offset:]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("b3", "b4", "scanner_source"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    scanner = (a.scanner_source / SCANNER).resolve()
    sys.path.insert(0, str(scanner))
    scan = importlib.import_module("token_count").scan
    result = dict(scanner_sha256=sha((scanner/"token_count.py").read_bytes()),
                  layout_check="same tokens and line numbers after prefixing spaces on all nonempty lines",
                  files={})
    for lang, names in (("java", ("Billing.java",)), ("okkama", OKKAMA_FILES)):
        for name in names:
            raw = sources(a, lang, name)
            old, new = (s.decode("utf-8") for s in raw)
            for source in (old, new):
                inspect_layout(scan, source)
            row = dict(**counts(scan, old, new),
                       sha256_before=sha(raw[0]), sha256_after=sha(raw[1]))
            if lang == "java":
                old_pre, old_post = split_wire(old)
                new_pre, new_post = split_wire(new)
                row["java_pre_wire_including_imports"] = counts(scan, old_pre, new_pre)
                row["java_wire_and_tail"] = counts(scan, old_post, new_post)
            result["files"][f"{lang}/{name}"] = row
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
