#!/usr/bin/env bash
# Public G01 calibration, not the scored harness.
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$root"
toolchain="$(realpath "${1:?pass the official Linux x86_64 v0.7.4 package root}")"
out="${2:?pass a fresh output directory (must not already exist)}"
test "$(uname -m)" = x86_64
test "$(uname -s)" = Linux
export LC_ALL=C TZ=UTC
unset OKKAMA_STD OKKAMA_PATH OKKAMA_HOME OKKAMA_TRACE SPARROW_CORE_STATS SPARROW_CORE_DUMP SPARROW_CORE_UNOPTIMIZED SPARROW_CORE_PLAIN
export PYTHONDONTWRITEBYTECODE=1
compiler="$toolchain/bin/okkama"
runtime="$toolchain/bin/sparrow"
printf '%s  %s\n' \
 f1b48a7c651720b423f342d676d03a8e3ad466e6427cafe4fc5b5f62d4bae5b9 "$compiler" \
 4e113ccf3ca2668f04c4dd302b8f608f9f1892d8b958f14626eda962dba09006 "$runtime" | sha256sum -c
test "$("$compiler" --version)" = "okkama 0.7.4"
test "$("$runtime" --version)" = "sparrow 0.7.4"
sha256sum -c SHA256SUMS
mkdir -- "$out"
out="$(realpath "$out")"
{
    uname -srm
    "$compiler" --version
    "$compiler" env | awk -v root="$toolchain" '{ i = index($0, root); if (i) print substr($0,1,i-1) "<toolchain>" substr($0,i+length(root)); else print }'
    "$runtime" --version
    python3 --version
    bash --version | sed -n 1p
} > "$out/environment.txt"
fixture=controls/g01-baseline.jsonl
checker=controls/payment_compare.py
python3 "$checker" input "$fixture" > "$out/input.jsonl"
for a in cap projection; do
  files=(arms/"$a"/{main,ledger,wire,summary_consumer,timeline_consumer,membership_consumer}.ok)
  "$compiler" fmt --check "${files[@]}"
  "$compiler" check "${files[@]}"
  "$compiler" build "${files[@]}" -o "$out/$a.spb"
  "$runtime" check "$out/$a.spb"
  for mode in 0 1; do
    run="$out/$a-$mode"
    rc=0
    SPARROW_CORE_INTERPRET="$mode" "$runtime" run "$out/$a.spb" \
      < "$out/input.jsonl" > "$run.jsonl" 2> "$run.stderr" || rc=$?
    printf '%s\n' "$rc" > "$run.exit"
    python3 "$checker" compare "$fixture" "$run.jsonl" --candidate-exit "$rc" | tee "$run.compare"
    test "$rc" = 0
    test ! -s "$run.stderr"
  done
done
(cd "$out"
 for f in {cap,projection}-{0,1}.jsonl; do
    cmp cap-0.jsonl "$f"
    printf '%s  %s\n' cc0c391bb9b888ca9c5cdb971bf68e23f96da67e06e2b5d58cdfb0a776124e8e "$f" | sha256sum -c
 done
 sha256sum -- *.jsonl *.spb *.stderr *.exit *.compare environment.txt > SHA256SUMS
)
