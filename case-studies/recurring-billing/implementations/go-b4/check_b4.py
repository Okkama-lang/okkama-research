#!/usr/bin/env python3
"""Check Go B4 against committed neutral fixtures and the pinned Go B3 control."""

import argparse
import json
from pathlib import Path
import subprocess


def canonical(data):
    return [json.dumps(json.loads(row), sort_keys=True) for row in data.splitlines()]


def run(binary, config, commands):
    return subprocess.run([binary, config], input=commands, capture_output=True)


def check(binary, config, case):
    proc = run(binary, config, (case / "commands.jsonl").read_bytes())
    assert proc.returncode == 0 and not proc.stderr, (case.name, config.name, proc.stderr)
    actual = canonical(proc.stdout)
    expected = canonical((case / "expected.jsonl").read_bytes())
    assert len(actual) == len(expected), (case.name, config.name, len(actual), len(expected))
    for row, (got, want) in enumerate(zip(actual, expected), 1):
        assert got == want, (case.name, config.name, row, got, want)
    print(f"{case.name}/{config.name}: {len(expected)} matching typed receipts")
    return len(expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("b4", type=Path)
    parser.add_argument("b3", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2] / "fixtures" / "b4"
    b4 = args.b4.resolve(strict=True)
    b3 = args.b3.resolve(strict=True)
    count = 0
    for case in sorted(p for p in root.iterdir() if p.is_dir()):
        for config in sorted(case.glob("config*.json")):
            count += check(b4, config, case)
    control = root / "b3-no-schedule-control"
    old = control / "config-b3.json"
    baseline = check(b3, old, control)
    commands = (root / "boundary-replay" / "commands.jsonl").read_bytes()
    for binary in (b3, b4):
        proc = run(binary, old, commands)
        assert proc.returncode == 2 and not proc.stdout and proc.stderr, (binary, proc)
    print(f"{count} Go B4 typed receipts, {baseline} separate original B3 control receipts; both reject schedule traces under B3 before any output")


if __name__ == "__main__":
    main()
