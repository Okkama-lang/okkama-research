#!/usr/bin/env python3
"""Reproduce the unscored Okkama H2 calibration; keep raw diagnostics and exits."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
ARMS = ("S", "A")
CONTROLS = tuple(f"h2_{n:02d}_control" for n in range(1, 7))
VARIANTS = (
    "h2_01_history", "h2_02_bare", "h2_02_unrelated", "h2_03_discharge",
    "h2_03_explicit_ignore", "h2_04_captured", "h2_05_exceeds", "h2_06_stale",
)

CURRENT = "current captured events=2\n"
STALE = "current authorized events=1\n"
OLD = "audit authorized events=1\n"
NEW = "audit captured events=2\n"
RESPONSE = {
    **dict.fromkeys(("h2_01_control", "h2_02_control", "h2_02_unrelated", "h2_04_control"), CURRENT),
    "h2_01_history": CURRENT + OLD, "h2_02_bare": STALE,
    "h2_03_control": NEW + CURRENT, "h2_03_discharge": NEW + STALE,
    "h2_03_explicit_ignore": STALE,
    "h2_04_captured": "rejected invalid_state\n" + CURRENT,
    "h2_05_control": CURRENT + OLD, "h2_05_exceeds": "rejected exceeds_remaining\n" + STALE,
    "h2_06_control": CURRENT + OLD + NEW, "h2_06_stale": STALE + OLD + NEW,
}
EXCLUDED = {
    ("S", "h2_02_bare"): b"cases/h2_02_bare.ok:9:5: semantic error: Successor action result must be used",
    ("S", "h2_03_explicit_ignore"): b'cases/h2_03_explicit_ignore.ok:6:9: semantic error: Successor action result must be used; binding "_" can leave scope without consumption',
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def capture(out, name, args, env=None):
    proc = subprocess.run(args, cwd=HERE, capture_output=True, env=env, check=False)
    (out / f"{name}.stdout").write_bytes(proc.stdout)
    (out / f"{name}.stderr").write_bytes(proc.stderr)
    (out / f"{name}.exit").write_text(f"{proc.returncode}\n")
    return proc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new directory for all raw evidence")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    provenance = {"classification": "calibration-only", "host": platform.platform(),
                  "sources": {}, "tools": {}, "runs": []}
    for cmd in ("okkama", "sparrow"):
        binary = shutil.which(cmd)
        if binary is None:
            parser.error(f"{cmd} not found")
        version = capture(out, cmd + "-version", [cmd, "--version"])
        if version.returncode != 0 or version.stdout.strip() != f"{cmd} 0.7.4".encode():
            parser.error(f"exact toolchain {cmd} 0.7.4 required")
        provenance["tools"][cmd] = {"version": version.stdout.decode().strip(),
                                     "sha256": digest(Path(binary))}
    failures = 0
    for case in CONTROLS + VARIANTS:
        for arm in ARMS:
            prefix = f"{arm}-{case}"
            paths = [f"cases/{case}.ok", f"arms/{arm}.ok", "common.ok"]
            for path in paths:
                provenance["sources"][path] = digest(HERE / path)
            bytecode = out / (prefix + ".spb")
            checked = capture(out, prefix + ".check", ["okkama", "check", *paths])
            row = {"case": case, "arm": arm, "check_exit": checked.returncode, "run_exit": {},
                   "source_sha256": {p: provenance["sources"][p] for p in paths}}
            provenance["runs"].append(row)
            target_diagnostic = EXCLUDED.get((arm, case))
            if target_diagnostic:
                matched = checked.returncode == 1 and checked.stderr.strip() == target_diagnostic
                row["reproduced"] = matched
                print(f"{prefix}: {'intended compile-time rejection' if matched else 'DIAGNOSTIC DIFFERS'}")
                failures += not matched
                continue
            if checked.returncode != 0:
                row["reproduced"] = False
                print(f"{prefix}: UNEXPECTED CHECK FAILURE")
                failures += 1
                continue
            built = capture(out, prefix + ".build", ["okkama", "build", *paths, "-o", str(bytecode)])
            row["build_exit"] = built.returncode
            if built.returncode != 0:
                row["reproduced"] = False
                print(f"{prefix}: UNEXPECTED BUILD FAILURE")
                failures += 1
                continue
            verified = capture(out, prefix + ".verify", ["sparrow", "check", str(bytecode)])
            row["bytecode_check_exit"] = verified.returncode
            matched = verified.returncode == 0
            for mode in ("jit", "interpreter"):
                env = {**os.environ, "SPARROW_CORE_INTERPRET": "1" if mode == "interpreter" else "0"}
                ran = capture(out, prefix + ".run-" + mode, ["sparrow", "run", str(bytecode)], env)
                row["run_exit"][mode] = ran.returncode
                matched &= ran.returncode == 0 and not ran.stderr and ran.stdout == RESPONSE[case].encode()
            row["reproduced"] = bool(matched)
            print(f"{prefix}: {'expected exact stdout on both engines' if matched else 'RUNTIME DIFFERS'}")
            failures += not matched
    (out / "manifest.json").write_text(json.dumps(provenance, indent=2) + "\n")
    print(f"{len(provenance['runs'])} caller × arm cells tested; {failures} did not reproduce")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
