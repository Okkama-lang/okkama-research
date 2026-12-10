#!/usr/bin/env python3
"""Calibrate against public recurring-billing commands and an independent oracle."""
import json
from pathlib import Path
import subprocess
import sys

def run(cmd, config, inputs):
    return subprocess.run([*cmd, str(config)], input=inputs, capture_output=True, check=False)

def typed(node):
    if isinstance(node, list):
        return (list, tuple(map(typed, node)))
    if isinstance(node, dict):
        return (dict, tuple(sorted((k, typed(v)) for k, v in node.items())))
    return (type(node), node)

def output(result, label):
    if result.returncode or result.stderr:
        raise SystemExit(f"{label}: exit {result.returncode}: {result.stderr.decode()}")
    return [typed(json.loads(line)) for line in result.stdout.splitlines()]

def main():
    if len(sys.argv) < 4 or sys.argv[2] != "--":
        raise SystemExit("usage: check_public.py RECURRING_BILLING_DIR -- CANDIDATE [ARG ...]")
    public = Path(sys.argv[1]).resolve()
    candidate = sys.argv[3:]
    oracle = [sys.executable, str(public / "oracle" / "oracle.py")]
    roots = [public / "implementations" / "java-b3" / name
             for name in ("captures-regression", "captures-b3")]
    traces = [child for root in roots for child in sorted(root.iterdir()) if child.is_dir()]
    if not traces:
        raise SystemExit("public traces not found")
    total = 0
    for trace in traces:
        inputs = (trace / "input.jsonl").read_bytes()
        config = trace / "config.json"
        expected = output(run(oracle, config, inputs), f"{trace.name} oracle")
        actual = output(run(candidate, config, inputs), f"{trace.name} candidate")
        captured = [typed(json.loads(row)) for row in (trace / "stdout.jsonl").read_bytes().splitlines()]
        if len(actual) != len(expected) or expected != captured:
            raise SystemExit(f"{trace.name}: incorrect receipt count or inconsistent public capture")
        for index, (left, right) in enumerate(zip(actual, expected), 1):
            if left != right:
                raise SystemExit(f"{trace.name}:{index}:\n{left!r}\n!=\n{right!r}")
        total += len(actual)
        print(f"{trace.name}: {len(actual)}/{len(expected)}")
    config = traces[0] / "config.json"
    good = b'{"step":"ok","op":"advance","client_id":"client","key":"key","day":5}\n'
    malformed = [
        b'{"step":"dup","op":"advance","client_id":"client","key":"key","day":1,"day":2}\n',
        b'{"step":"decimal","op":"advance","client_id":"client","key":"key","day":1.0}\n',
        b'{"step":"exponent","op":"advance","client_id":"client","key":"key","day":1e0}\n',
        b'{"step":"big","op":"advance","client_id":"client","key":"key","day":4294967296}\n',
        b'{"step":"trail","op":"advance","client_id":"client","key":"key","day":1} {}\n',
        good,
    ]
    for index, bad in enumerate(malformed, 1):
        failed = run(candidate, config, good + bad)
        if failed.returncode != 2 or failed.stdout or not failed.stderr:
            raise SystemExit(f"malformed control {index} did not fail closed")
    print(f"{len(traces)} traces, {total} exact typed receipts; {len(malformed)} malformed controls rejected")
if __name__ == "__main__":
    main()
