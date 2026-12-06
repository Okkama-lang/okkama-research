# Okkama payment pilot: G01 calibration

Independent G01 implementation of the synthetic payment ledger. It reads
only the input JSONL, not the expected data. This is a calibration candidate,
not a scored result. It does not implement Δ1, Δ2, Δ3, or matched ablations yet.

- `ledger.ok`: immutable ledger and typed outcomes. The accepted capture and
  expiry paths use the same private successor to change payment state, totals,
  and the journal together. Eligibility remains a domain check, not a claim
  that the compiler excludes out-of-order wire commands. Failed writes are
  memoized with their normalized typed payload; matching retries never post.
- `wire.ok`: consumes typed `Payment::Summary` and movement observations for
  JSON serialization. No private payment fields are required by the consumer.
- `main.ok`: standard JSON and UTF-8 input/output only. A `Cell<Ledger>` retains
  the current immutable ledger between input lines. The shared harness validates
  the input envelope, including allowed ID/key characters.

## Build and calibrate

Use the official [Okkama v0.7.4 release][release], source
[`ff74aa0a`][source], with `okkama` and `sparrow` from the same package on
your path. From the repository root in Bash:

```bash
set -e
tmp=$(mktemp -d)
fixture=case-studies/payment/fixtures/g01-baseline.jsonl
files=(implementations/okkama/{main,ledger,wire}.ok)
okkama --version
sparrow --version
okkama fmt --check "${files[@]}"
okkama check "${files[@]}"
okkama build "${files[@]}" -o "$tmp/payment.spb"
sparrow check "$tmp/payment.spb"
python3 tooling/payment/payment_compare.py input "$fixture" > "$tmp/input.jsonl"
for mode in 0 1; do
    rc=0
    SPARROW_CORE_INTERPRET=$mode sparrow run "$tmp/payment.spb" \
        < "$tmp/input.jsonl" > "$tmp/output-$mode.jsonl" 2> "$tmp/stderr-$mode.txt" || rc=$?
    python3 tooling/payment/payment_compare.py compare \
        "$fixture" "$tmp/output-$mode.jsonl" --candidate-exit "$rc"
done
printf 'Raw calibration artifacts: %s\n' "$tmp"
```

Validated on Linux x86_64 with both Sparrow JIT (0) and interpreter (1).
Both passed all 16 G01 responses and emitted byte-identical stdout:
SHA-256 `cc0c391bb9b888ca9c5cdb971bf68e23f96da67e06e2b5d58cdfb0a776124e8e`.

Verified Linux x86_64 artifact digests (SHA-256):

| Artifact | Digest |
| --- | --- |
| `okkama-0.7.4-linux-x86_64.tar.gz` | `b1d3fcaadaf85dc36bd73bc78ff39e679734f57b3088e0902baf8ad4324150c2` |
| `bin/okkama` | `f1b48a7c651720b423f342d676d03a8e3ad466e6427cafe4fc5b5f62d4bae5b9` |
| `bin/sparrow` | `4e113ccf3ca2668f04c4dd302b8f608f9f1892d8b958f14626eda962dba09006` |

This checks observable behavior only. There are no timings or conclusions
about language guarantees. Use deterministic inputs and preserve both raw
stdout and the comparator verdict for any later run.

[release]: https://github.com/Okkama-lang/okkama/releases/tag/v0.7.4
[source]: https://github.com/Okkama-lang/okkama/commit/ff74aa0aaf2ef922e3928179ca26634ef4c72faf
