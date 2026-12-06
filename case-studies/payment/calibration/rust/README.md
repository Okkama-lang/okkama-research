# Rust Δ2 representation calibration (G01)

Apply the observation-boundary setup patch to the original Rust G01 snapshot
first. Record the client hash before applying the second patch. The second patch
touches only the internal money representation. Disk persistence, API changes,
and performance conclusions are out of scope.

The baseline stores authorized and captured amounts as fields. The variant
derives both from successful movements; the declined event still records the
requested amount but does not count towards authorized funds. State transitions,
idempotency, events, output types, and consumer source are unchanged. Baseline
recurring operations, partial operations, or commits made after this snapshot
are not silently added to this calibration. No ranking or timing is implied.

Run from repository root with the published G01 implementation and shared tooling.
Both patches are applied to disposable copies:

```sh
set -eu
r=$(pwd)
patches="$r/case-studies/payment/calibration/rust"
f="$r/case-studies/payment/fixtures/g01-baseline.jsonl"
p="$r/tooling/payment/payment_compare.py"
tmp=$(mktemp -d)
d="$tmp/source"
mkdir -p "$d/baseline/implementations"
cp -R "$r/implementations/rust" "$d/baseline/implementations/"
patch -d "$d/baseline" -p1 < "$patches/0001-rust-observation-boundary.patch"
cp -R "$d/baseline" "$d/variant"
patch -d "$d/variant" -p1 < "$patches/0002-rust-delta2-event-derived-totals.patch"
cmp "$d/baseline/implementations/rust/src/consumer.rs" "$d/variant/implementations/rust/src/consumer.rs"
cmp "$d/baseline/implementations/rust/Cargo.lock" "$d/variant/implementations/rust/Cargo.lock"
sha256sum "$d/baseline/implementations/rust/src/consumer.rs"
python3 "$p" input "$f" > "$tmp/in"
for tree in baseline variant; do
  export CARGO_TARGET_DIR="$tmp/$tree-build"
  cargo +1.89.0 build --locked --manifest-path "$d/$tree/implementations/rust/Cargo.toml"
  rc=0
  "$CARGO_TARGET_DIR/debug/payment-pilot" < "$tmp/in" > "$tmp/$tree.out" 2> "$tmp/$tree.err" || rc=$?
  python3 "$p" compare "$f" "$tmp/$tree.out" --candidate-exit "$rc"
done
cmp "$tmp/baseline.out" "$tmp/variant.out"
```
