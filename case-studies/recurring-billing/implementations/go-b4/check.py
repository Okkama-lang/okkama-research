#!/usr/bin/env python3
"""Check public pre-existing B0–B3 fixtures; never time a candidate."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

def execute(command, config, trace):
    return subprocess.run([*command, str(config)], input=trace, text=True,
                          encoding="utf-8", capture_output=True)

def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: check.py BUILT_GO_ADAPTER")
    adapter = Path(sys.argv[1]).resolve(strict=True)
    root = Path(__file__).resolve().parents[2]
    fixtures = sorted(root.glob("fixtures/*.json"))
    for revision in ("b1", "b2", "b3"):
        fixtures.extend(sorted(root.glob(f"implementations/okkama-{revision}/fixtures/*.json")))
    assert len(fixtures) == 13, [str(path) for path in fixtures]
    count = 0
    with TemporaryDirectory() as tmp:
        config = Path(tmp) / "config.json"
        for path in fixtures:
            fixture = json.loads(path.read_text(encoding="utf-8"))
            config.write_text(json.dumps(fixture["config"]), encoding="utf-8")
            trace = "".join(json.dumps(step["in"]) + "\n" for step in fixture["steps"])
            expected = [step["out"] for step in fixture["steps"]]
            processes = (
                execute([str(adapter)], config, trace),
                execute([sys.executable, str(root / "oracle/oracle.py")], config, trace),
            )
            for proc in processes:
                assert proc.returncode == 0 and not proc.stderr, (path, proc.args, proc.returncode, proc.stderr)
                output = [json.loads(line) for line in proc.stdout.splitlines()]
                assert len(output) == len(expected), (path, proc.args, len(output), len(expected))
                for i, (got, want) in enumerate(zip(output, expected), 1):
                    # JSON serialization keeps bool distinct from integer.
                    assert json.dumps(got, sort_keys=True) == json.dumps(want, sort_keys=True), (path, proc.args, i, got, want)
            count += len(expected)
            print(f"{path.name}: {len(expected)}/{len(expected)}")
        invalid = (
            trace + '{"step":"dup","step":"two","op":"list_invoices","subscription_id":"s"}\n',
            trace + '{"step":"dup","op":"advance","day":1e0,"client_id":"c","key":"k"}\n',
            trace + '{"step":"dup","op":"start","subscription_id":"x","plan":"basic","trial":null,"client_id":"c","key":"k"}\n',
            trace + trace.splitlines()[0] + "\n",
        )
        for bad in invalid:
            proc = execute([str(adapter)], config, bad)
            assert proc.returncode == 2 and not proc.stdout and proc.stderr, proc
    print(f"{len(fixtures)} public fixtures; {count} golden receipts match both adapters; {len(invalid)} malformed whole traces rejected before execution")

if __name__ == "__main__":
    main()

