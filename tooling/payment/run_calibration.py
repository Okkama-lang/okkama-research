#!/usr/bin/env python3
"""Run a trusted local payment adapter against one public calibration fixture."""
import argparse
import hashlib
import json
import math
import platform
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CASES = {
    "g01": ("g01-baseline.jsonl", []),
    "g02": ("g02-delta1.jsonl", ["--stage", "delta1"]),
    "g03-allow": ("g03-allow-eligible.jsonl", ["--stage", "delta3", "--policy", "allow-eligible"]),
    "g03-limit": ("g03-per-refund-limit.jsonl", ["--stage", "delta3", "--policy", "per-refund-limit"]),
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv=None):
    raw = sys.argv[1:] if argv is None else argv
    parser = argparse.ArgumentParser(description=__doc__, epilog="Separate the adapter command with --.")
    parser.add_argument("--case", choices=CASES, default="g01")
    parser.add_argument("--out", type=Path, required=True, help="new directory for raw artifacts")
    parser.add_argument("--candidate", required=True, help="candidate name or reference-control label")
    parser.add_argument("--toolchain", required=True, help="observed build/runtime version (or control version)")
    parser.add_argument("--timeout", type=float, default=30)
    if "--" not in raw:
        parser.error("an adapter command must follow --")
    split = raw.index("--")
    args = parser.parse_args(raw[:split])
    command = raw[split + 1:]
    if not command or not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("provide a command and a finite positive timeout")

    fixture_name, flags = CASES[args.case]
    fixture = REPO / "case-studies" / "payment" / "fixtures" / fixture_name
    comparator = [sys.executable, str(HERE / "payment_compare.py")]
    inp = subprocess.run(
        [*comparator, "input", str(fixture), *flags], check=True, stdout=subprocess.PIPE
    ).stdout
    args.out.mkdir(parents=True, exist_ok=False)
    input_path = args.out / "input.jsonl"
    stdout_path = args.out / "stdout.jsonl"
    stderr_path = args.out / "stderr.txt"
    input_path.write_bytes(inp)
    timed_out = False
    launch_error = False
    with input_path.open("rb") as stdin, stdout_path.open("wb") as stdout, stderr_path.open("wb") as stderr:
        try:
            rc = subprocess.run(command, stdin=stdin, stdout=stdout, stderr=stderr,
                                timeout=args.timeout).returncode
        except subprocess.TimeoutExpired:
            rc, timed_out = 124, True
        except OSError as exc:
            stderr.write((str(exc) + "\n").encode())
            rc, launch_error = 127, True
    compared = subprocess.run(
        [*comparator, "compare", str(fixture), str(stdout_path), *flags, "--candidate-exit", str(rc)],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    )
    (args.out / "comparison.txt").write_bytes(compared.stdout)
    metadata = {
        "classification": "calibration-only", "candidate": args.candidate,
        "toolchain_reported": args.toolchain, "command": command, "case": args.case,
        "fixture_sha256": sha256(fixture), "comparator_sha256": sha256(HERE / "payment_compare.py"),
        "input_sha256": sha256(input_path), "stdout_sha256": sha256(stdout_path),
        "stderr_sha256": sha256(stderr_path), "platform": platform.platform(),
        "python": platform.python_version(), "candidate_exit": rc,
        "timed_out": timed_out, "launch_error": launch_error, "timeout_seconds": args.timeout,
        "comparison_exit": compared.returncode,
    }
    (args.out / "run.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(compared.stdout.decode(errors="replace").rstrip())
    return 0 if rc == 0 and compared.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
