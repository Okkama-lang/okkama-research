"""Verify the Okkama B4 candidate against a frozen neutral fixture directory."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

SOURCE = ("main.ok", "domain.ok", "ledger.ok", "wire.ok", "collection.ok", "catalog.ok")


def run(cmd, *, stdin=None, env=None, cwd=None):
    return subprocess.run(cmd, input=stdin, capture_output=True, env=env, cwd=cwd)


def canonical(data):
    return [json.dumps(json.loads(line), sort_keys=True, separators=(",", ":"))
            for line in data.splitlines()]


def check(root, oracle):
    source_dir = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as temp:
        app = Path(temp) / "billing.spb"
        for command in [
            ["okkama", "fmt", "--check", *SOURCE],
            ["okkama", "check", *SOURCE],
            ["okkama", "build", *SOURCE, "-o", str(app)],
            ["sparrow", "check", str(app)],
        ]:
            proc = run(command, cwd=source_dir)
            assert proc.returncode == 0, (command, proc.stderr.decode())
        for case in sorted(p for p in root.iterdir() if p.is_dir()):
            requests = (case / "commands.jsonl").read_bytes()
            expected = canonical((case / "expected.jsonl").read_bytes())
            for config in sorted(case.glob("config*.json")):
                outputs = []
                for mode in ["0", "1"]:
                    proc = run(["sparrow", "run", str(app), str(config)], stdin=requests,
                               env=dict(os.environ, SPARROW_CORE_INTERPRET=mode), cwd=source_dir)
                    assert proc.returncode == 0 and not proc.stderr, proc.stderr.decode()
                    actual = canonical(proc.stdout)
                    assert actual == expected, (case.name, config.name, mode, actual, expected)
                    outputs.append(proc.stdout)
                assert outputs[0] == outputs[1], (case.name, config.name)
                print(f"{case.name}/{config.name}: {len(expected)} identical typed receipts per engine")

        b3_config = root / "b3-no-schedule-control" / "config-b3.json"
        schedule_trace = (root / "boundary-replay" / "commands.jsonl").read_bytes()
        invalid = run(["python3", str(oracle), str(b3_config)], stdin=schedule_trace)
        assert invalid.returncode == 2 and not invalid.stdout and b"invalid tag" in invalid.stderr
        print("Neutral ingress rejected entire B3 schedule trace with no receipts")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", type=lambda p: Path(p).resolve())
    parser.add_argument("oracle", type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    check(args.fixtures, args.oracle)
