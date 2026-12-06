#!/usr/bin/env python3
"""Generate and validate an unscored equal-work G01 batch, without timing."""
import argparse
from collections import Counter
import hashlib
from itertools import zip_longest
import json
from pathlib import Path
import sys

SCHEMA = "payment-w1-g01-v1"
WRITE = {"authorize", "capture", "expire"}
FRESH = {"fresh-accepted", "fresh-rejected"}
CATEGORIES = FRESH | {"replay-success", "replay-error", "key-conflict", "read"}
FILES = ("input.jsonl", "expected.jsonl")
MAX_ACCOUNTS = 50000
MARKER = object()

# Each motif is a hand-specified finite script, not a generic state engine.
# Commands interleave across payment IDs, but preserve this order within an ID.
SCRIPTS = {
    "captured": ("authorize", "summary-open", "partial", "capture", "replay-auth",
                 "capture-key-conflict", "capture-after-terminal"),
    "expired": ("early", "authorize", "replay-early", "expire", "replay-expire",
                "capture-after-terminal"),
    "declined": ("authorize", "declined-capture", "replay-declined-capture",
                 "duplicate-authorize"),
    "authorized": ("authorize", "partial", "excess", "bad-amount",
                   "replay-bad-amount"),
}


def line(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), sort_keys=True,
                      allow_nan=False).encode("ascii") + b"\n"


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def token(seed, purpose, index):
    return hashlib.sha256(f"{SCHEMA}:{seed}:{purpose}:{index}".encode("ascii")).digest()


def account(seed, index):
    # Assign all four motifs once per complete group of four. Seeded lane
    # order and varying amounts; no dependency on PRNG implementation.
    states = sorted(SCRIPTS, key=lambda x: token(seed, x, index // 4))
    amount = 2 + int.from_bytes(token(seed, "amount", index)[:2], "big") % 9999
    return (f"p-{index:05d}", states[index % 4], amount, 10 + index * 3)


def event(key, kind, at, amount):
    return dict(key=key, kind=kind, at=at, amount=amount)


def summary(payment, state, amount):
    return dict(payment=payment, state=state,
                authorized=(0 if state == "declined" else amount),
                captured=(amount if state == "captured" else 0), refunded=0)


def timeline(state, amount, at):
    posted = [event("z-auth", "declined" if state == "declined" else "authorized",
                    at, amount)]
    if state == "captured":
        # Same timestamp, lexical key breaks the tie, not insertion order.
        posted.append(event("a-capture", "captured", at, amount))
    elif state == "expired":
        # Explicit timestamp earlier than the first event; timestamp affects
        # presentation, not legal transition ordering.
        posted.append(event("early-expiry", "expired", at - 1, 0))
    return sorted(posted, key=lambda item: (item["at"], item["key"]))


def action(motif, payment, state, amount, at):
    auth = dict(op="authorize", payment=payment, key="z-auth", at=at,
                amount=amount, approved=state != "declined")
    captured = dict(op="capture", payment=payment, key="a-capture", at=at, amount=amount)
    early = {**captured, "key": "early-capture", "at": at - 2}
    expiry = dict(op="expire", payment=payment, key="early-expiry", at=at - 1)
    declined = {**captured, "key": "denied-by-state"}
    bad_amount = {**captured, "key": "bad-amount", "amount": 0}
    approved = dict(payment=payment, result="authorized")
    done = dict(payment=payment, result="captured", amount=amount)
    expired = dict(payment=payment, result="expired")
    if motif == "authorize":
        return auth, {**approved, "result": "declined" if state == "declined" else
                      "authorized"}, "fresh-accepted"
    if motif == "summary-open":
        return dict(op="summary", payment=payment), {"summary": summary(payment, "authorized", amount)}, "read"
    if motif == "partial":
        return {**captured, "key":"partial", "amount": amount - 1}, {"error":"partial_not_supported"}, "fresh-rejected"
    if motif == "capture":
        return captured, done, "fresh-accepted"
    if motif == "replay-auth":
        return auth, approved, "replay-success"
    if motif == "capture-key-conflict":
        return {**captured, "at": at + 1}, {"error": "key_conflict"}, "key-conflict"
    if motif == "capture-after-terminal":
        return {**captured, "key": "terminal"}, {"error":"invalid_state"}, "fresh-rejected"
    if motif == "early":
        return early, {"error":"unknown_payment"}, "fresh-rejected"
    if motif == "replay-early":
        return early, {"error":"unknown_payment"}, "replay-error"
    if motif == "expire":
        return expiry, expired, "fresh-accepted"
    if motif == "replay-expire":
        return expiry, expired, "replay-success"
    if motif in {"declined-capture", "replay-declined-capture"}:
        return declined, {"error":"invalid_state"}, ("replay-error" if motif.startswith("replay") else
                                                     "fresh-rejected")
    if motif == "duplicate-authorize":
        return {**auth, "key":"duplicate-auth"}, {"error":"already_exists"}, "fresh-rejected"
    if motif == "excess":
        return {**captured, "key":"excess", "amount": amount + 1}, {"error":"exceeds_remaining"}, "fresh-rejected"
    if motif in {"bad-amount", "replay-bad-amount"}:
        return bad_amount, {"error":"invalid_amount"}, ("replay-error" if motif.startswith("replay") else
                                                        "fresh-rejected")
    raise AssertionError(f"unknown motif {motif}")


def planned(seed, accounts):
    profiles = [account(seed, i) for i in range(accounts)]
    order = sorted(range(accounts), key=lambda i: (token(seed, "interleave", i), i))
    for phase in range(max(map(len, SCRIPTS.values()))):
        for i in order:
            profile = profiles[i]
            script = SCRIPTS[profile[1]]
            if phase < len(script):
                yield action(script[phase], *profile)
    for i in order:
        payment, state, amount, at = profiles[i]
        yield dict(op="summary", payment=payment), {"summary": summary(payment, state, amount)}, "read"
        yield dict(op="timeline", payment=payment), {"timeline": timeline(state, amount, at)}, "read"
    for op in ("summary", "timeline"):
        yield dict(op=op, payment="never-created"), {"error":"unknown_payment"}, "read"
    yield dict(op="summaries"), {"summaries": [summary(*profile[:3]) for profile in profiles]}, "read"


def rows(seed, accounts):
    for index, (cmd, reply, category) in enumerate(planned(seed, accounts), 1):
        step = f"s-{index:07d}"
        yield {"step": step, **cmd}, {"step": step, **reply}, category


class Counts:
    def __init__(self):
        self.ops = Counter()
        self.category = Counter()
        self.errors = Counter()
        self.effects = Counter()
        self.scanned_payments = 0
        self.scanned_posts = 0

    def add(self, cmd, reply, category):
        self.ops[cmd["op"]] += 1
        self.category[category] += 1
        if "error" in reply:
            self.errors[reply["error"]] += 1
        if category == "fresh-accepted":
            self.effects[reply["result"]] += 1
        self.scanned_posts += len(reply.get("timeline", ()))
        self.scanned_payments += len(reply.get("summaries", ()))

    def record(self):
        writes = sum(v for k, v in self.ops.items() if k in WRITE)
        all_rows = self.ops.total()
        reads = self.category["read"]
        replays = self.category["replay-success"] + self.category["replay-error"]
        posts = self.category["fresh-accepted"]
        if sum(self.effects.values()) != posts or posts != self.scanned_posts:
            raise ValueError("final observed timeline post count disagrees with fresh accepted writes")
        return {
            "commands": all_rows, "writes": writes, "reads": reads, "exact_replays": replays,
            "ratios": {"read_rows_over_all": [reads, all_rows],
                       "exact_replay_over_writes": [replays, writes]},
            "ops": dict(sorted(self.ops.items())),
            "dispositions": {k: self.category[k] for k in sorted(CATEGORIES)},
            "errors": dict(sorted(self.errors.items())),
            "posted_by_kind": dict(sorted(self.effects.items())),
            "posted": posts, "payments": self.scanned_payments,
        }


def generate(out, seed, accounts):
    out.mkdir(parents=True, exist_ok=False)
    counts, canonical = Counts(), hashlib.sha256()
    with (out / FILES[0]).open("wb") as inp, (out / FILES[1]).open("wb") as exp:
        for cmd, reply, category in rows(seed, accounts):
            inp.write(line(cmd))
            payload = line(reply)
            exp.write(payload)
            canonical.update(payload)
            counts.add(cmd, reply, category)
    manifest = {
        "classification": "public-development-unscored",
        "schema": SCHEMA, "stage": "baseline", "seed": seed, "accounts": accounts,
        "files_sha256": {name: file_hash(out / name) for name in FILES},
        "canonical_expected_sha256": canonical.hexdigest(),
        "generator_sha256": file_hash(Path(__file__)),
        "counts": counts.record(),
    }
    (out / "manifest.json").write_bytes(line(manifest))
    return manifest


def shared_tooling(path):
    sys.path.insert(0, str(path.resolve()))
    import payment_compare
    if Path(payment_compare.__file__).resolve().parent != path.resolve():
        raise ValueError("cannot locate the requested public payment comparator")
    return payment_compare


def verify(fixture, actual, status, comparator):
    if status != 0:
        raise ValueError(f"candidate process exit {status}, cannot qualify")
    manifests = list(comparator.read_jsonl(fixture / "manifest.json"))
    if len(manifests) != 1 or not isinstance(manifests[0], dict):
        raise ValueError("manifest must contain exactly one object")
    manifest = manifests[0]
    shape = {"classification", "schema", "stage", "seed", "accounts", "files_sha256",
             "canonical_expected_sha256", "generator_sha256", "counts"}
    comparator.fields(manifest, shape, "manifest")
    if (manifest["schema"], manifest["stage"], manifest["classification"]) != (
            SCHEMA, "baseline", "public-development-unscored"):
        raise ValueError("not a W1 public G01 development fixture")
    comparator.integer(manifest["seed"], 0, (1 << 64) - 1, "manifest seed")
    comparator.integer(manifest["accounts"], 4, MAX_ACCOUNTS, "manifest accounts")
    hashes = {name: file_hash(fixture / name) for name in FILES}
    if manifest["files_sha256"] != hashes or manifest["generator_sha256"] != file_hash(Path(__file__)):
        raise ValueError("fixture or generator digest mismatch")
    if fixture.resolve() in actual.resolve().parents:
        if actual.name in {*FILES, "manifest.json"}:
            raise ValueError("provide candidate stdout, not fixture data itself")
    if actual.resolve() in {(fixture / f).resolve() for f in (*FILES, "manifest.json")}:
        raise ValueError("provide candidate stdout, not fixture data itself")
    streams = [comparator.read_jsonl(p) for p in (fixture / FILES[0], fixture / FILES[1], actual)]
    planned_rows = rows(manifest["seed"], manifest["accounts"])
    counts, canonical = Counts(), hashlib.sha256()
    for i, group in enumerate(zip_longest(planned_rows, *streams, fillvalue=MARKER), 1):
        if any(value is MARKER for value in group):
            raise ValueError(f"row count mismatch at row {i}")
        plan, got_cmd, got_expected, observed = group
        cmd, want, category = plan
        comparator.validate_input(got_cmd, f"fixture input {i}")
        if cmd != got_cmd:
            raise ValueError(f"generated input mismatch at row {i}")
        normalize = comparator.normalized_response
        # Reject malformed or duplicate list members, then represent unordered
        # summaries as arrays ordered by payment ID for canonical bytes.
        def checked_output(value, label):
            value = normalize(value, cmd, label)
            if "summaries" in value:
                index = value["summaries"]
                return {**value, "summaries": [index[k] for k in sorted(index)]}
            return value
        checked = checked_output(observed, f"candidate output {i}")
        if want != checked_output(got_expected, f"fixture output {i}") or want != checked:
            raise ValueError(f"typed output disagreement at {cmd['step']} ({cmd['op']})")
        canonical.update(line(checked))
        counts.add(cmd, checked, category)
    record = counts.record()
    if line(record) != line(manifest["counts"]) or canonical.hexdigest() != manifest["canonical_expected_sha256"]:
        raise ValueError("observed effects or canonical byte digest disagree with manifest")
    raw_hash = file_hash(actual)
    return {
        "classification": manifest["classification"], "candidate_exit": status,
        "raw_output_sha256": raw_hash, "canonical_output_sha256": canonical.hexdigest(),
        "manifest_sha256": file_hash(fixture / "manifest.json"),
        "comparator_sha256": file_hash(Path(comparator.__file__)), "counts": record,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="action", required=True)
    gen = cmds.add_parser("generate")
    gen.add_argument("--out", type=Path, required=True)
    gen.add_argument("--seed", type=int, required=True)
    gen.add_argument("--accounts", type=int, required=True)
    val = cmds.add_parser("verify")
    val.add_argument("--fixture", type=Path, required=True)
    val.add_argument("--actual", type=Path, required=True)
    val.add_argument("--candidate-exit", type=int, required=True)
    val.add_argument("--tooling", type=Path, required=True, help="directory with public payment_compare.py")
    args = parser.parse_args()
    try:
        if args.action == "generate":
            if not (0 <= args.seed < 1 << 64 and 4 <= args.accounts <= MAX_ACCOUNTS):
                raise ValueError(f"seed must be uint64 and accounts in [4, {MAX_ACCOUNTS}]")
            result = generate(args.out, args.seed, args.accounts)
        else:
            result = verify(args.fixture, args.actual, args.candidate_exit, shared_tooling(args.tooling))
        sys.stdout.buffer.write(line(result))
        return 0
    except (ValueError, ImportError, OSError, UnicodeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
