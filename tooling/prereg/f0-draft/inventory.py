#!/usr/bin/env python3
"""Verify committed public inputs and print a deterministic draft inventory."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

repo, tree = map(Path, sys.argv[1:])
here = Path(__file__).resolve().parent
pins = json.loads((here / "pins.json").read_text())
commit = pins["research_commit"]
paths = (here / "paths.txt").read_text().splitlines()


def git(*args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def records():
    rows = git("ls-tree", "-r", "-z", commit, "--", *paths).split(b"\0")
    for row in sorted(rows[0:-1], key=lambda item: item.split(b"\t", 1)[1]):
        meta, name = row.decode("utf-8").split("\t", 1)
        mode, kind, oid = meta.split()
        assert kind == "blob" and mode in {"100644", "100755"}, row
        blob = git("cat-file", "blob", oid)
        unpacked = tree / name
        assert unpacked.is_file() and not unpacked.is_symlink(), name
        assert blob == unpacked.read_bytes(), name
        yield {
            "path": name,
            "size_bytes": len(blob),
            "git_blob": oid,
            "git_mode": mode,
            "sha256": hashlib.sha256(blob).hexdigest(),
        }


entries = list(records())
for selector in paths:
    assert any(e["path"] == selector or e["path"].startswith(selector + "/") for e in entries), selector
assert {e["path"] for e in entries} == {
    p.relative_to(tree).as_posix() for p in tree.rglob("*") if p.is_file()
}, "unexpected or missing files"
print(json.dumps({"status": "draft_inventory", "pins": pins, "entries": entries},
                 sort_keys=True, indent=2, ensure_ascii=True))
