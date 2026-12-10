"""Run the B4 Java candidate against the neutral fixtures."""
import argparse
import json
from pathlib import Path
import subprocess

def canonical(data):
    return [json.dumps(json.loads(line), sort_keys=True, separators=(",", ":"))
            for line in data.splitlines()]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", type=Path)
    args = parser.parse_args()
    adapter = Path(__file__).resolve().with_name("run")
    for case in sorted(p for p in args.fixtures.iterdir() if p.is_dir()):
        requests = (case / "commands.jsonl").read_bytes()
        expected = canonical((case / "expected.jsonl").read_bytes())
        for config in sorted(case.glob("config*.json")):
            proc = subprocess.run([adapter, config], input=requests, capture_output=True)
            assert proc.returncode == 0 and not proc.stderr, (case.name, proc.stderr.decode())
            assert canonical(proc.stdout) == expected, (case.name, config.name)
            print(f"{case.name}/{config.name}: {len(expected)} identical typed receipts")
    invalid = subprocess.run([adapter, args.fixtures / "b3-no-schedule-control/config-b3.json"],
        input=(args.fixtures / "boundary-replay/commands.jsonl").read_bytes(), capture_output=True)
    assert invalid.returncode == 2 and not invalid.stdout and b"requires b4" in invalid.stderr
    print("Java ingress rejected entire B3 schedule trace with no receipts")

if __name__ == "__main__":
    main()
