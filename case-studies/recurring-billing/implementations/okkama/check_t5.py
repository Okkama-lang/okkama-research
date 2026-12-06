#!/usr/bin/env python3
"""Reproduce the published, unscored B0/T5 compatibility check."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
T5_SHA = "db9198ddb868cb1bcfb2763810513f10f33dfb3fffcc81fef5efe64228070917"
LINUX_AMD64_TOOLS = {
    "okkama": "f1b48a7c651720b423f342d676d03a8e3ad466e6427cafe4fc5b5f62d4bae5b9",
    "sparrow": "4e113ccf3ca2668f04c4dd302b8f608f9f1892d8b958f14626eda962dba09006",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def no_constant(value):
    raise ValueError(f"not a JSON constant: {value}")


def parse(text):
    return json.loads(text, object_pairs_hook=unique_object, parse_constant=no_constant)


def typed(value):
    # JSON lexical encoding keeps Bool, Int and Float distinct; Python == doesn't.
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def record(out, label, cmd, *, input_data=None, env=None):
    run = subprocess.run(cmd, cwd=HERE, input=input_data, capture_output=True, env=env)
    (out / f"{label}.stdout").write_bytes(run.stdout)
    (out / f"{label}.stderr").write_bytes(run.stderr)
    (out / f"{label}.exit").write_text(f"{run.returncode}\n")
    if run.returncode:
        raise RuntimeError(f"{label}: exit {run.returncode}; see stderr in output")
    return run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="directory must not exist")
    parser.add_argument("--verify-linux-amd64-pins", action="store_true", help="require exact pinned Linux x86-64 binary digests")
    args = parser.parse_args()
    fixture_path = args.fixture.resolve()
    out = args.out.resolve()
    if sha(fixture_path) != T5_SHA:
        raise ValueError("fixture does not match the pinned public T5 bytes")
    fixture = parse(fixture_path.read_bytes())
    out.mkdir(parents=True, exist_ok=False)
    tools = {}
    for tool in ("okkama", "sparrow"):
        binary = shutil.which(tool)
        if binary is None:
            raise RuntimeError(f"{tool} missing from PATH")
        digest = sha(Path(binary))
        ver = record(out, f"{tool}-version", [tool, "--version"]).stdout.strip().decode()
        if ver != f"{tool} 0.7.4" or (
            args.verify_linux_amd64_pins and digest != LINUX_AMD64_TOOLS[tool]
        ):
            raise RuntimeError(f"wrong {tool} binary: {ver}, SHA256 {digest}")
        tools[tool] = {"version": ver, "sha256": digest}
    files = ("main.ok", "domain.ok", "ledger.ok", "wire.ok")
    record(out, "format", ["okkama", "fmt", "--check", *files])
    record(out, "source-check", ["okkama", "check", *files])
    bytecode = out / "billing.spb"
    record(out, "build", ["okkama", "build", *files, "-o", str(bytecode)])
    record(out, "verify", ["sparrow", "check", str(bytecode)])
    config = out / "config.json"
    config.write_text(typed(fixture["config"]) + "\n")
    requests = "".join(typed(row["in"]) + "\n" for row in fixture["steps"]).encode()
    (out / "input.jsonl").write_bytes(requests)
    expected = [typed(row["out"]) for row in fixture["steps"]]
    report = {
        "classification": "public unscored calibration",
        "fixture_sha256": T5_SHA,
        "toolchain": tools,
        "source_sha256": {file: sha(HERE / file) for file in files},
        "modes": {},
    }
    for mode, flag in (("jit", "0"), ("interpreter", "1")):
        result = record(
            out, mode, ["sparrow", "run", str(bytecode), str(config)],
            input_data=requests, env={**os.environ, "SPARROW_CORE_INTERPRET": flag},
        )
        observed = [typed(parse(line)) for line in result.stdout.splitlines()]
        if result.stderr or observed != expected:
            for index, (exp, got) in enumerate(zip(expected, observed), 1):
                if exp != got:
                    raise ValueError(f"{mode}: first different receipt {index}")
            raise ValueError(f"{mode}: unexpected stderr or different receipt count")
        report["modes"][mode] = {
            "receipts": len(observed), "exit": result.returncode,
            "stdout_sha256": sha(out / f"{mode}.stdout"),
        }
        print(f"PASS {mode}: {len(observed)} exact typed receipts")
    (out / "manifest.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    if (out / "jit.stdout").read_bytes() != (out / "interpreter.stdout").read_bytes():
        raise ValueError("typed receipts match, but stdout bytes differ between engines")
    print("Both modes produced byte-identical stdout")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
