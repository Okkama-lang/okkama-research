"""Reproduce the neutral recurring-billing oracle against an authored fixture."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def unique_dict(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def bad_number(value):
    raise ValueError(f"noninteger JSON number {value!r}")


def parse(text):
    return json.loads(text, object_pairs_hook=unique_dict,
                      parse_float=bad_number, parse_constant=bad_number)


def exact(value):
    # JSON serialization, unlike Python equality, distinguishes true from 1.
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args()
    fixture = parse(args.fixture.read_text(encoding="utf-8"))
    rows = fixture["steps"]
    expected = [row["out"] for row in rows]
    if not expected:
        raise ValueError("the fixture must contain at least one receipt")
    with tempfile.TemporaryDirectory() as work:
        config = Path(work) / "config.json"
        config.write_text(exact(fixture["config"]), encoding="utf-8")
        ran = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("oracle.py")), str(config)],
            input="".join(exact(row["in"]) + "\n" for row in rows),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8",
            timeout=30, check=False,
        )
    if ran.returncode or ran.stderr:
        raise ValueError(f"oracle exit={ran.returncode}; stderr={ran.stderr.strip()!r}")
    actual = [parse(line) for line in ran.stdout.splitlines()]
    if len(actual) != len(expected):
        raise ValueError(f"got {len(actual)} receipts, expected {len(expected)}")
    for step, (a, e) in enumerate(zip(actual, expected), start=1):
        if exact(a) != exact(e):
            raise ValueError(f"receipt {step} differs\nexpected: {exact(e)}\nactual: {exact(a)}")
    print(f"PASS: {len(expected)} typed receipts and ordered event arrays match")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, OSError, subprocess.TimeoutExpired) as exc:
        sys.exit(f"FAIL: {exc}")
