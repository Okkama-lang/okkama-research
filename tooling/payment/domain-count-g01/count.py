#!/usr/bin/env python3
"""Count archived G01 physical code lines under a reviewed range manifest."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
CATS = ("domain", "boundary", "mixed", "other")


def code_lines(source, rust=False):
    """Subset lexer for inspected sources: C-style comments, escaped quotes, Go raw strings."""
    block = False
    quote = None
    for n, line in enumerate(source.split("\n"), 1):
        i = 0
        substantive = bool(quote and line.strip())
        while i < len(line):
            ch, pair = line[i], line[i:i + 2]
            if block:
                if pair == "*/":
                    block, i = False, i + 2
                    continue
            elif quote:
                if ch == quote:
                    quote = None
                elif ch == "\\" and quote != "`":
                    i += 1
            elif pair == "//":
                break
            elif pair == "/*":
                block, i = True, i + 2
                continue
            elif not ch.isspace():
                substantive = True
                if rust and ch == "'":
                    lifetime = re.match(r"'[A-Za-z_]\w*", line[i:])
                    if lifetime and not line[i + lifetime.end():].startswith("'"):
                        i += lifetime.end()
                        continue
                if ch in "\"'`":
                    quote = ch
            i += 1
        if quote and quote != "`":
            raise ValueError(f"unclosed single-line quote at physical line {n}")
        if substantive:
            yield n
    if block or quote:
        raise ValueError("unclosed comment or raw string")


def classify(source, regions, rust=False):
    physical = len(source.splitlines())
    by_line = {}
    for kind, spans in regions.items():
        if kind not in CATS:
            raise ValueError(f"unknown category {kind}")
        for span in spans:
            a, *end = map(int, span.split("-"))
            b = end[0] if end else a
            if len(end) > 1 or not 1 <= a <= b <= physical:
                raise ValueError(f"invalid range {span}")
            for n in range(a, b + 1):
                if n in by_line:
                    raise ValueError(f"overlapping range at {n}")
                by_line[n] = kind
    selected = {c: [] for c in CATS}
    for n in code_lines(source, rust=rust):
        if n not in by_line:
            raise ValueError(f"unclassified code line {n}")
        selected[by_line[n]].append(n)
    return selected


def count(repo, manifest):
    commit = manifest["commit"]
    def show(ref, path):
        return subprocess.check_output(["git", "-C", repo, "show", f"{ref}:{path}"])
    old = manifest["calibrated_commit"]
    fp = manifest["fixture"]
    fixture = show(commit, fp)
    if fixture != show(old, fp) or hashlib.sha256(fixture).hexdigest() != manifest["fixture_sha256"]:
        raise ValueError("G01 fixture does not match calibrated bytes")
    result = {"commit": commit, "calibrated_commit": old, "fixture_rows": len(fixture.splitlines()), "languages": {}}
    for language, paths in manifest["files"].items():
        totals = dict.fromkeys(CATS, 0)
        files = {}
        for path, spans in paths.items():
            raw = show(commit, path)
            if raw != show(old, path):
                raise ValueError(f"{path} differs from calibrated source")
            counted = classify(raw.decode("utf-8"), spans, rust=path.endswith(".rs"))
            counts = {k: len(v) for k, v in counted.items()}
            files[path] = {"sha256": hashlib.sha256(raw).hexdigest(),
                           "counts": counts, "code_lines": counted}
            for cat in CATS:
                totals[cat] += counts[cat]
        result["languages"][language] = {
            "total": sum(totals.values()), "counts": totals, "files": files}
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", nargs="?", type=Path, default=HERE / "upstream")
    args = parser.parse_args()
    manifest = json.loads((HERE / "manifest.json").read_text())
    print(json.dumps(count(args.repo, manifest), indent=2))
