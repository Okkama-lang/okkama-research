#!/usr/bin/env python3
"""Public full-only calibration; saves complete runtime and comparison observations."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
PINS = {
    "okkama": "f1b48a7c651720b423f342d676d03a8e3ad466e6427cafe4fc5b5f62d4bae5b9",
    "sparrow": "4e113ccf3ca2668f04c4dd302b8f608f9f1892d8b958f14626eda962dba09006",
}
G01 = "72a4a961709c0844bccf68f1e55ba8c7d65e4726a6fb2ef1208113b83a18feb0"
WIRES = ("g01-baseline", "partial-full-only")
COMPARE = "controls/payment_compare.py"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(args, *, data=None, mode=None):
    env = dict(os.environ)
    env.pop("SPARROW_CORE_INTERPRET", None)
    if mode is not None:
        env["SPARROW_CORE_INTERPRET"] = str(mode)
    process = subprocess.run(args, cwd=ROOT, env=env, input=data, capture_output=True)
    return process


def check(args):
    p = run(args)
    if p.returncode != 0:
        raise RuntimeError(f"{Path(args[0]).name} exit {p.returncode}: {p.stderr.decode()}")
    return p.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("toolchain", type=Path, help="complete official Linux x86-64 v0.7.4 package")
    parser.add_argument("out", type=Path, help="new directory for raw observations and manifest")
    config = parser.parse_args()
    binaries = {name: config.toolchain.resolve() / "bin" / name for name in PINS}
    manifest = {
        "classification": "public-calibration",
        "target": "Linux x86_64",
        "platform": platform.platform(),
        "python": platform.python_version(),
        "archive_sha256_expected": "b1d3fcaadaf85dc36bd73bc78ff39e679734f57b3088e0902baf8ad4324150c2",
        "tools": {},
        "sources": {},
        "commands": {
            "qualify": [
                "okkama fmt --check <S-or-A> scaffold.ok <caller-files>",
                "okkama check <S-or-A> scaffold.ok <caller-files>",
                "okkama build <S-or-A> scaffold.ok <caller-files> -o <temporary.spb>",
                "sparrow check <temporary.spb>",
            ],
            "run": "SPARROW_CORE_INTERPRET=<0|1> sparrow run <temporary.spb>",
            "wire_input": "python3 controls/payment_compare.py input controls/<fixture>.jsonl --stage baseline",
            "wire_check": "python3 controls/payment_compare.py compare controls/<fixture>.jsonl <stdout> --stage baseline --candidate-exit <exit>",
            "typed_check": "compare exact stdout bytes to controls/<control>.expected",
        },
        "runs": [],
    }
    for name, binary in binaries.items():
        identity = digest(binary)
        version = check([binary, "--version"]).decode().strip()
        if identity != PINS[name] or version != f"{name} 0.7.4":
            raise ValueError(f"{name}: toolchain pin mismatch")
        manifest["tools"][name] = {"version": version, "binary_sha256": identity}
    if digest(ROOT / "controls/g01-baseline.jsonl") != G01:
        raise ValueError("G01 fixture pin mismatch")
    out = config.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    for path in sorted([ROOT / "run.py", *ROOT.glob("*.ok"), *ROOT.glob("arms/*.ok"),
                        *ROOT.glob("jsonl/*.ok"), *ROOT.glob("controls/*")]):
        if path.is_file():
            manifest["sources"][path.relative_to(ROOT).as_posix()] = digest(path)

    fixture_input = {}
    for case in WIRES:
        fixture = f"controls/{case}.jsonl"
        fixture_input[case] = check([sys.executable, COMPARE, "input", fixture, "--stage", "baseline"])
        (out / f"{case}.input.jsonl").write_bytes(fixture_input[case])

    expected_first = {}
    with tempfile.TemporaryDirectory() as d:
        for arm in ("S", "A"):
            variants = {
                "jsonl": ["jsonl/main.ok", "jsonl/ledger.ok", "jsonl/wire.ok"],
                "smoke": ["consumer.ok", "controls/smoke.ok"],
                "refusal": ["exact-observer.ok", "controls/refusal.ok"],
            }
            for category, caller in variants.items():
                source_set = [f"arms/{arm}.ok", "scaffold.ok", *caller]
                binary = Path(d) / f"{arm}-{category}.spb"
                check([binaries["okkama"], "fmt", "--check", *source_set])
                check([binaries["okkama"], "check", *source_set])
                check([binaries["okkama"], "build", *source_set, "-o", binary])
                check([binaries["sparrow"], "check", binary])
                for case in WIRES if category == "jsonl" else (category,):
                    for mode in (0, 1):
                        wire = case in WIRES
                        stem = out / f"{case}.{arm}-{mode}"
                        process = run([binaries["sparrow"], "run", binary],
                                      data=fixture_input.get(case, b""), mode=mode)
                        stdout = stem.with_name(stem.name + ".stdout")
                        stdout.write_bytes(process.stdout)
                        stem.with_name(stem.name + ".stderr").write_bytes(process.stderr)
                        stem.with_name(stem.name + ".exit").write_text(f"{process.returncode}\n")
                        if wire:
                            checked = run([sys.executable, COMPARE, "compare",
                                           f"controls/{case}.jsonl", stdout, "--stage", "baseline",
                                           "--candidate-exit", str(process.returncode)])
                            stem.with_name(stem.name + ".compare").write_bytes(checked.stdout + checked.stderr)
                            match = checked.returncode == 0
                        else:
                            match = process.stdout == (ROOT / f"controls/{case}.expected").read_bytes()
                        same = process.stdout == expected_first.setdefault(case, process.stdout)
                        ok = match and same and process.returncode == 0 and not process.stderr
                        manifest["runs"].append({
                            "case": case, "arm": arm, "engine": "JIT" if mode == 0 else "interpreter",
                            "exit": process.returncode, "stdout_sha256": digest(stdout),
                            "passed": ok,
                        })
                        print(f"{case} {arm}/{mode}: {'PASS' if ok else 'FAIL'}")
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return 0 if all(row["passed"] for row in manifest["runs"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
