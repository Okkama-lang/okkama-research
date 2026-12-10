"""Replay the frozen trace and a bounded, generated interval matrix."""
import argparse
from hashlib import sha256
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BINARIES = {
    "okkama": "f1b48a7c651720b423f342d676d03a8e3ad466e6427cafe4fc5b5f62d4bae5b9",
    "sparrow": "4e113ccf3ca2668f04c4dd302b8f608f9f1892d8b958f14626eda962dba09006",
}

def need(ok, detail):
    if not ok:
        raise RuntimeError(detail)

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def run(argv, data=None, mode=None, permit_stderr=False):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("OKKAMA_", "SPARROW_CORE_"))}
    env.update(LC_ALL="C.UTF-8", TZ="UTC")
    if mode is not None:
        env["SPARROW_CORE_INTERPRET"] = str(mode)
    p = subprocess.run(argv, cwd=HERE, input=data, env=env, capture_output=True)
    need(p.returncode == 0 and (permit_stderr or not p.stderr),
         (argv, p.returncode, p.stdout[-1000:], p.stderr))
    return p.stdout if not permit_stderr else p.stderr

def unique_object(pairs):
    result = {}
    for name, value in pairs:
        need(name not in result, f"duplicate JSON object key: {name}")
        result[name] = value
    return result

def bad_constant(value):
    raise ValueError(f"invalid JSON constant: {value}")

def comparable(data):
    return [json.dumps(json.loads(line, object_pairs_hook=unique_object,
                                  parse_constant=bad_constant), sort_keys=True)
            for line in data.splitlines()]

def compare(expected, actual, label):
    expected, actual = comparable(expected), comparable(actual)
    need(len(expected) == len(actual), (label, len(expected), len(actual)))
    for n, (want, got) in enumerate(zip(expected, actual, strict=True), start=1):
        need(want == got, (label, n, want, got))
    return len(expected)

def matrix_commands():
    intervals = itertools.combinations(range(7), 2)
    rows = []
    for (a, b), (i, j) in itertools.product(intervals, repeat=2):
        rows.extend(("book a 12 13", f"book b {a} {b}", f"book c {i} {j}",
                     "cancel c", f"move a {i} {j}", "get a", "get b",
                     "cancel a", "cancel b"))
    return ("\n".join(rows) + "\n").encode("ascii")

def negative_controls(compiler, sparrow, tmp, data, truth):
    # Standard business-logic changes only; original candidate remains untouched.
    source = (HERE / "reservation.ok").read_text()
    changes = [
        ("closed boundary", "self.start < end && start < self.end",
         "self.start <= end && start <= self.end", 9),
        ("discard old booking on refusal",
         'Decision(schedule: self, result: Result.bare("overlap"))',
         'Decision(schedule: Schedule(reservations: others), result: Result.bare("overlap"))', 13),
    ]
    for label, before, after, first_difference in changes:
        need(source.count(before) == 1, ("negative source anchor", label))
        variant = Path(tmp) / "variant.ok"
        variant.write_text(source.replace(before, after))
        spb = str(variant.with_suffix(".spb"))
        run([compiler, "build", str(variant), "-o", spb])
        for mode in (0, 1):
            got = comparable(run([sparrow, "run", spb], data, mode))
            want = comparable(truth)
            need(len(got) == len(want), ("negative control row count", label, mode))
            first = next((i for i, (x, y) in enumerate(zip(got, want), 1) if x != y), None)
            need(first == first_difference, ("negative control first difference", label, mode, first))
        print(f"Negative control {label!r}: both modes first differ at row {first_difference}")

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("package", type=Path)
    ap.add_argument("--negative-controls", action="store_true")
    opts = ap.parse_args()
    for line in (HERE / "PROTOCOL.sha256").read_text().splitlines():
        pin, fname = line.split()
        need(digest(HERE / fname) == pin, f"protocol pin changed: {fname}")
    compiler, sparrow = (str((opts.package / "bin" / f).resolve())
                         for f in ("okkama", "sparrow"))
    for name, path in (("okkama", compiler), ("sparrow", sparrow)):
        need(digest(Path(path)) == BINARIES[name], f"wrong binary for {name}")
        print(run([path, "--version"]).decode().strip())
    jdk = run(["java", "-version"], permit_stderr=True).decode().splitlines()[0]
    print(jdk)
    need('version "21.' in jdk, "Java 21 required")
    frozen = (HERE / "commands.txt").read_bytes()
    truth = (HERE / "expected.jsonl").read_bytes()
    generated = matrix_commands()
    oracle = [sys.executable, "-B", "oracle.py"]
    compare(truth, run(oracle, frozen), "neutral oracle vs handwritten fixture")
    matrix_truth = run(oracle, generated)
    need(len(comparable(matrix_truth)) == 441 * 9, "matrix oracle count")
    with tempfile.TemporaryDirectory() as t:
        spb = str(Path(t) / "reservation.spb")
        run([compiler, "fmt", "--check", "reservation.ok"])
        run([compiler, "check", "reservation.ok"])
        run([compiler, "build", "reservation.ok", "-o", spb])
        run([sparrow, "check", spb])
        for label, tool, mode in (("Java", ["java", "Reservation.java"], None),
                                  ("Sparrow JIT", [sparrow, "run", spb], 0),
                                  ("Sparrow interpreter", [sparrow, "run", spb], 1)):
            a = compare(truth, run(tool, frozen, mode), label + " frozen")
            b = compare(matrix_truth, run(tool, generated, mode), label + " matrix")
            print(f"{label}: {a} frozen + {b} matrix typed receipts match")
        if opts.negative_controls:
            negative_controls(compiler, sparrow, t, frozen, truth)
    print("Protocol, oracle, both comparison arms and both Sparrow modes PASS")

if __name__ == "__main__":
    main()
