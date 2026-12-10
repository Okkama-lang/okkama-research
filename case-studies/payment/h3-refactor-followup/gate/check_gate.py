"""Strict, scoped Okkama 0.7.4 source-surface and downstream compatibility gate."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PIN = {
    "okkama": "f1b48a7c651720b423f342d676d03a8e3ad466e6427cafe4fc5b5f62d4bae5b9",
    "sparrow": "4e113ccf3ca2668f04c4dd302b8f608f9f1892d8b958f14626eda962dba09006",
}

BASELINE = {
    "cap": "d21843f1a8454541f0a8f9bb14afd07d2355b7146bec58ed89addbe700f8c487",
    "projection": "68e8c6af264bf8fb122c688df68977283e43b04f8df3a2ba7905f67cbf63e25b",
}

def require(condition, error):
    if not condition:
        raise RuntimeError(error)

def run(*cmd, cwd=None, mode=None):
    env = None if mode is None else dict(os.environ, SPARROW_CORE_INTERPRET=str(mode))
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True)
    require(p.returncode == 0 and not p.stderr, (cmd, p.returncode, p.stderr.decode()))
    return p.stdout

def no_body(item):
    return {key: value for key, value in item.items() if key != "body"}

def surface(compiler, path):
    source = json.loads(run(compiler, "ast", path, "--format", "json"))
    require(source["node"] == "Program", "unexpected AST root")
    output = []
    for item in source["items"]:
        kind = item["node"]
        if kind == "EnumDecl":
            output.append(item)
            continue
        require(kind == "ObjectDecl", f"unknown top-level declaration in scoped AST: {kind}")
        fields = {}
        members = []
        for m in item["members"]:
            if m["node"] == "HasDecl":
                for name in m["names"]:
                    fields[name] = [m["type"], m["default"]]
        for m in item["members"]:
            kind = m["node"]
            if kind == "HasDecl" or kind == "ActionDecl" and m["visibility"] == "hidden":
                continue
            if kind == "ShorthandConstructor":
                sig = no_body(m)
                sig["resolved_fields"] = [[f, *fields[f]] for f in m["fields"]]
                members.append(sig)
            elif kind in ("FullConstructor", "ActionDecl"):
                members.append(no_body(m))
            elif kind == "CapDecl":
                members.append(dict(m, fields=[no_body(f) for f in m["fields"]]))
            else:
                raise RuntimeError(f"unknown member declaration in scoped AST: {kind}")
        output.append(dict(item, members=members))
    return dict(module=source["module"], imports=source["imports"], items=output)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("toolchain", type=Path)
    p.add_argument("baseline", type=Path, help="h3-baseline/arms")
    p.add_argument("after_cap", type=Path, help="changed cap ledger.ok")
    p.add_argument("after_projection", type=Path, help="changed projection ledger.ok")
    args = p.parse_args()
    compiler, vm = [(args.toolchain / "bin" / name).resolve() for name in PIN]
    for name, tool in zip(PIN, (compiler, vm)):
        require(sha(tool) == PIN[name], f"Unexpected {name} binary for pinned Linux x86_64 0.7.4")
    client_manifest = dict((name, digest) for digest, name in
                           map(str.split, (HERE / "CONSUMERS.sha256").read_text().splitlines()))
    expected = (HERE / "expected.txt").read_bytes()
    receipt = {}
    for arm, candidate in (("cap", args.after_cap), ("projection", args.after_projection)):
        base = (args.baseline / arm / "ledger.ok").resolve()
        candidate = candidate.resolve()
        require(sha(base) == BASELINE[arm], f"{arm}: baseline source digest changed")
        before = surface(compiler, base)
        after = surface(compiler, candidate)
        require(before == after, f"{arm}: public surface changed")
        require(sha(base) != sha(candidate), f"{arm}: no refactor")
        client = HERE / f"consumer-{arm}.ok"
        require(sha(client) == client_manifest[client.name], f"{arm}: client hash differs")
        for ledger in (base, candidate):
            with tempfile.TemporaryDirectory() as temp:
                temp = Path(temp)
                (temp / "ledger.ok").write_bytes(ledger.read_bytes())
                (temp / "main.ok").write_bytes(client.read_bytes())
                run(compiler, "check", "main.ok", cwd=temp)
                run(compiler, "build", "main.ok", "-o", "run.spb", cwd=temp)
                run(vm, "check", "run.spb", cwd=temp)
                for mode in (0, 1):
                    out = run(vm, "run", "run.spb", cwd=temp, mode=mode)
                    require(out == expected, (arm, ledger.name, mode, out))
        receipt[arm] = {
            "baseline": sha(base),
            "after": sha(candidate),
            "client": sha(client),
            "surface": hashlib.sha256(json.dumps(before, sort_keys=True).encode()).hexdigest(),
            "JIT": "baseline and refactor match",
            "interpreter": "baseline and refactor match",
        }
    print(json.dumps(receipt, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
