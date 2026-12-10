#!/usr/bin/env python3
"""Compare Scala B4 to the frozen public B4 traces and check the B3 wire gate."""
from pathlib import Path
import sys

from check_public import output, run

def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: check_b4.py B4_FIXTURE_DIRECTORY")
    directory = Path(sys.argv[1]).resolve()
    candidate = [str(Path(__file__).resolve().parent / "run")]
    total = 0
    traces = sorted(folder for folder in directory.iterdir() if folder.is_dir())
    if not traces:
        raise SystemExit("no B4 traces found")
    for trace in traces:
        inputs = (trace / "commands.jsonl").read_bytes()
        expected = output(run(["cat"], trace / "expected.jsonl", b""), f"{trace.name} golden")
        result = output(run(candidate, trace / "config.json", inputs), f"{trace.name} B4")
        if result != expected:
            first = next((i for i, pair in enumerate(zip(result, expected), 1)
                          if pair[0] != pair[1]), None)
            raise SystemExit(f"{trace.name}: mismatch at {first}; got {len(result)}, wanted {len(expected)}")
        if (trace / "config-b3.json").exists():
            b3 = output(run(candidate, trace / "config-b3.json", inputs), f"{trace.name} B3")
            if b3 != result:
                raise SystemExit(f"{trace.name}: B4 without scheduling changed B3 receipts")
            good, *_ = inputs.splitlines()
            bad = b'{"step":"old","op":"schedule_switch","client_id":"buyer","key":"old","subscription_id":"test","plan":"basic"}'
            rejected = run(candidate, trace / "config-b3.json", good + b"\n" + bad + b"\n")
            if rejected.returncode != 2 or rejected.stdout or not rejected.stderr:
                raise SystemExit("B3 failed to reject unsupported scheduling before running the trace")
        total += len(result)
        print(f"{trace.name}: {len(result)}/{len(expected)}")
    print(f"{len(traces)} B4 traces, {total} exact typed receipts; B3 no-schedule parity and wire gate checked")

if __name__ == "__main__":
    main()
