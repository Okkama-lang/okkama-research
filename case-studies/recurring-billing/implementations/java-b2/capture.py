#!/usr/bin/env python3
"""Run public calibration sequentially, preserving exact adapter I/O and status."""
import hashlib
import json
import pathlib
import subprocess
import sys

from check import ROOT, compare


def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: capture.py NEW_OUTPUT_DIRECTORY FIXTURE.json ...")
    output = pathlib.Path(sys.argv[1])
    output.mkdir()
    failures = 0
    for name in sys.argv[2:]:
        fixture = pathlib.Path(name)
        raw_data = fixture.read_bytes()
        data = json.loads(raw_data)
        where = output / fixture.stem
        where.mkdir()
        config = where / "config.json"
        config.write_text(json.dumps(data["config"]) + "\n", encoding="utf-8")
        commands = "".join(json.dumps(item["in"]) + "\n" for item in data["steps"]).encode("utf-8")
        (where / "input.jsonl").write_bytes(commands)
        proc = subprocess.run([ROOT / "run", config], input=commands, capture_output=True, check=False)
        (where / "stdout.jsonl").write_bytes(proc.stdout)
        (where / "stderr.txt").write_bytes(proc.stderr)
        details = {"fixture": fixture.name, "fixture_sha256": hashlib.sha256(raw_data).hexdigest(),
                   "source_sha256": hashlib.sha256((ROOT / "Billing.java").read_bytes()).hexdigest(),
                   "exit_status": proc.returncode, "expected_receipts": len(data["steps"])}
        match = False
        if proc.returncode != 0:
            details["result"] = "nonzero_exit"
        elif proc.stderr:
            details["result"] = "unexpected_stderr"
        else:
            try:
                receipts = [json.loads(row) for row in proc.stdout.splitlines()]
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                details["result"] = "invalid_stdout"
                details["error"] = str(error)
            else:
                details["observed_receipts"] = len(receipts)
                try:
                    compare(receipts, [item["out"] for item in data["steps"]])
                except AssertionError as error:
                    details["result"] = "typed_receipt_difference"
                    details["error"] = str(error)
                else:
                    details["result"] = "exact_match"
                    match = True
        failures += not match
        (where / "result.json").write_text(json.dumps(details, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(details), flush=True)
    raise SystemExit(failures != 0)


if __name__ == "__main__":
    main()
