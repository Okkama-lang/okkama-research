# Rust payment baseline (G01 calibration)

Rust 1.89.0; Serde and serde_json, with transitive versions resolved by
`Cargo.lock`. The process accepts already validated commands as JSONL on stdin
and emits one JSONL response per command on stdout. Domain errors are normal
responses, while process/transport failures exit nonzero.

From the research repository root, with the pinned Rust toolchain installed:

```sh
set -eu
scratch=$(mktemp -d)
fixture=case-studies/payment/fixtures/g01-baseline.jsonl
export CARGO_TARGET_DIR="$scratch/target"
cargo +1.89.0 build --locked --manifest-path implementations/rust/Cargo.toml
python3 tooling/payment/payment_compare.py input "$fixture" > "$scratch/in.jsonl"
status=0
"$CARGO_TARGET_DIR/debug/payment-pilot" < "$scratch/in.jsonl" > "$scratch/out.jsonl" 2> "$scratch/stderr" || status=$?
python3 tooling/payment/payment_compare.py compare "$fixture" "$scratch/out.jsonl" --candidate-exit "$status"
```

This candidate separates typed command variants, ledger operations, and JSON
responses. Payment state is held in an in-memory ordered map; the separate replay
cache records failures as well as successes. Its timestamp and key ordering is
independent of invocation order. No partial operations, refund policies,
concurrency, durability, benchmark measurements, or cross-language findings are
included in G01.
