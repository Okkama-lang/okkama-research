#!/usr/bin/env python3
"""Reproduce unscored recurring-billing B0/B1/B2/B3 calibration controls."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FIXTURES = {
    "t5": "db9198ddb868cb1bcfb2763810513f10f33dfb3fffcc81fef5efe64228070917",
    "t1a": "7ca70dd915cf12ac2ac46466582c93c7acbbd4e07b4850ecd44a50ea4d47d17a",
    "t1b": "9846973a99dae4deca36f466bd2de471b859ddacacc92e19a15934bcac563c99",
    "t1c": "c07c8b1390127acfea82cb187ef0f443ee05e3022429d7c450299fd979621290",
    "t2a-late-retry2": "9c352c3abe358af972ea5603985de82344c6fb781e9fd69883c31136a7ec4c07",
    "t2a-late-retry3": "bedff9fc0507e6b868a1a6559f168291df3063b2de03d703196a04fb2652cc05",
    "t2b-early-paid-retry2": "3238b3ed732dc5c18c7b8b2124b7c1e76582e6a712e12bb0653cf5ec8dea9ccd",
    "t2b-early-paid-retry3": "5c170fd795ed0c7641427eb7ab50e8fe415604b0ea0ca67337655305619ffa0a",
    "t2c-third-exhaustion-retry3": "0ee6297647cf3fc7aac8f89eaf7ae750104cc27ecd7ed228e5ee19a5c90efc3f",
    "t2d-horizon-retry3": "2977d33ee9d2015e3ae9c8f5bd6278eadcfbfe48d3c0920b5f62bfc3a29e1814",
    "t3-sealed-pricing": "d8537d63f94fbb1d640fac133874bd4f7fd200a0385328d4ddeaa1462f0f5116",
    "t6a-trial-effective-boundary": "d3652314be44d9863202b114836c5f79baeb4a89b9bf50bd6d12e122fd68da4b",
    "t6b-switch-effective-boundary": "721e953a31f63f6e04b4ff0cd3654157524eab412b45fa4244138fc35ecfe088",
}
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


def record(out, label, cmd, *, source, input_data=None, env=None):
    run = subprocess.run(cmd, cwd=source, input=input_data, capture_output=True, env=env)
    (out / f"{label}.stdout").write_bytes(run.stdout)
    (out / f"{label}.stderr").write_bytes(run.stderr)
    (out / f"{label}.exit").write_text(f"{run.returncode}\n")
    if run.returncode:
        raise RuntimeError(f"{label}: exit {run.returncode}; see stderr in output")
    return run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=FIXTURES)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--source", type=Path, default=HERE)
    parser.add_argument("--out", type=Path, required=True, help="directory must not exist")
    parser.add_argument("--verify-linux-amd64-pins", action="store_true", help="require exact pinned Linux x86-64 binary digests")
    args = parser.parse_args()
    fixture_path = args.fixture.resolve()
    source = args.source.resolve()
    fixture_sha = FIXTURES[args.case]
    out = args.out.resolve()
    if sha(fixture_path) != fixture_sha:
        raise ValueError("fixture does not match the pinned calibration bytes")
    fixture = parse(fixture_path.read_bytes())
    out.mkdir(parents=True, exist_ok=False)
    tools = {}
    for tool in ("okkama", "sparrow"):
        binary = shutil.which(tool)
        if binary is None:
            raise RuntimeError(f"{tool} missing from PATH")
        digest = sha(Path(binary))
        ver = record(out, f"{tool}-version", [tool, "--version"], source=source).stdout.strip().decode()
        if ver != f"{tool} 0.7.4" or (
            args.verify_linux_amd64_pins and digest != LINUX_AMD64_TOOLS[tool]
        ):
            raise RuntimeError(f"wrong {tool} binary: {ver}, SHA256 {digest}")
        tools[tool] = {"version": ver, "sha256": digest}
    files = ("main.ok", "domain.ok", "ledger.ok", "wire.ok")
    files += tuple(name for name in ("collection.ok", "catalog.ok") if (source / name).is_file())
    record(out, "format", ["okkama", "fmt", "--check", *files], source=source)
    record(out, "source-check", ["okkama", "check", *files], source=source)
    bytecode = out / "billing.spb"
    record(out, "build", ["okkama", "build", *files, "-o", str(bytecode)], source=source)
    record(out, "verify", ["sparrow", "check", str(bytecode)], source=source)
    config = out / "config.json"
    config.write_text(typed(fixture["config"]) + "\n")
    requests = "".join(typed(row["in"]) + "\n" for row in fixture["steps"]).encode()
    (out / "input.jsonl").write_bytes(requests)
    expected = [typed(row["out"]) for row in fixture["steps"]]
    report = {
        "classification": "public unscored calibration",
        "fixture_sha256": fixture_sha,
        "case": args.case,
        "toolchain": tools,
        "source_sha256": {file: sha(source / file) for file in files},
        "modes": {},
    }
    for mode, flag in (("jit", "0"), ("interpreter", "1")):
        result = record(
            out, mode, ["sparrow", "run", str(bytecode), str(config)],
            source=source, input_data=requests, env={**os.environ, "SPARROW_CORE_INTERPRET": flag},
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
