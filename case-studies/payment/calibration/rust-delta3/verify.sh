#!/bin/sh
# From the research checkout: sh case-studies/payment/calibration/rust-delta3/verify.sh
set -eu
export LC_ALL=C CARGO_NET_OFFLINE=true
test "$#" -le 1 || { echo "usage: verify.sh [REPOSITORY_ROOT]" >&2; exit 2; }
src=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
repo=${1:-.}
parent="$repo/implementations/rust"
fixtures="$repo/case-studies/payment/fixtures"
tooling="$repo/tooling/payment/payment_compare.py"
test "$(rustc +1.89.0 --version)" = "rustc 1.89.0 (29483883e 2025-08-04)"
rustc +1.89.0 --version --verbose
cargo +1.89.0 --version
test "$(git hash-object "$parent/src/main.rs")" = 9aaf5ea31a98df0c50c0dd1bf6e513b6936ffb8d
test "$(git hash-object "$parent/Cargo.toml")" = a1f8bbb82b8872ba809f42766c8776a11a387703
test "$(git hash-object "$parent/Cargo.lock")" = 3ef0623d452c44cc2978593374e8259949f90c4d
test "$(git hash-object "$parent/rust-toolchain.toml")" = c762226d41b126aeea95406306a1836ea860df7d
for f in Cargo.toml Cargo.lock rust-toolchain.toml; do
    cmp "$parent/$f" "$src/delta1/$f"
    cmp "$parent/$f" "$src/src/$f"
done
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
build() {
  arm=$1 manifest=$2
  CARGO_TARGET_DIR="$tmp/build-$arm" cargo +1.89.0 build --offline --locked --manifest-path "$manifest"
  cp "$tmp/build-$arm/debug/payment-pilot" "$tmp/$arm"
}
# No shared target cache: identical package name/version can otherwise allow
# a relocated snapshot to reuse an executable from a different source tree.
build baseline "$parent/Cargo.toml"
build delta1 "$src/delta1/Cargo.toml"
build delta3 "$src/src/Cargo.toml"
CARGO_TARGET_DIR="$tmp/build-delta3" cargo +1.89.0 test --offline --locked --manifest-path "$src/src/Cargo.toml"
check() {
    exe=$1 tag=$2 fixture=$3 stage=$4 policy=${5:-}
    status=0
    python3 "$tooling" input "$fixture" --stage "$stage" ${policy:+--policy "$policy"} > "$tmp/$tag.in"
    "$tmp/$exe" ${policy:+--refund-policy "$policy"} < "$tmp/$tag.in" \
      > "$tmp/$tag.out" 2> "$tmp/$tag.err" || status=$?
    python3 "$tooling" compare "$fixture" "$tmp/$tag.out" --stage "$stage" ${policy:+--policy "$policy"} \
      --candidate-exit "$status"
    test ! -s "$tmp/$tag.err"
}
for arm in baseline delta1 delta3; do
    check "$arm" "g01-$arm" "$fixtures/g01-baseline.jsonl" baseline
done
cmp "$tmp/g01-baseline.out" "$tmp/g01-delta1.out"
cmp "$tmp/g01-baseline.out" "$tmp/g01-delta3.out"
check delta1 g02-delta1 "$fixtures/g02-delta1.jsonl" delta1
check delta3 g02-delta3 "$fixtures/g02-delta1.jsonl" delta1
cmp "$tmp/g02-delta1.out" "$tmp/g02-delta3.out"
"$tmp/delta3" --refund-policy allow-eligible < "$tmp/g02-delta3.in" > "$tmp/g02-explicit.out" 2> "$tmp/g02-explicit.err"
test ! -s "$tmp/g02-explicit.err"
cmp "$tmp/g02-delta1.out" "$tmp/g02-explicit.out"
check delta3 g03-allow "$fixtures/g03-allow-eligible.jsonl" delta3 allow-eligible
check delta3 g03-limit "$fixtures/g03-per-refund-limit.jsonl" delta3 per-refund-limit
cmp "$tmp/g03-allow.in" "$tmp/g03-limit.in"
status=0
"$tmp/delta3" --refund-policy unknown < "$tmp/g03-allow.in" > "$tmp/invalid.out" 2> "$tmp/invalid.err" || status=$?
test "$status" -eq 2
test ! -s "$tmp/invalid.out"
grep -Fx 'unknown refund policy: unknown' "$tmp/invalid.err" >/dev/null
(cd "$tmp"; sha256sum g0[123]-*.out g03-allow.in g03-limit.in)
