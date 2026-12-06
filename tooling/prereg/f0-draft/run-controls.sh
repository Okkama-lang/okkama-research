#!/usr/bin/env bash
# Invoked in the sanitized environment by run.sh.
set -euo pipefail
src=$1; toolchain=$2; out=$3
cd "$src"
base=case-studies/payment
compare=tooling/payment/payment_compare.py
oracle=tooling/payment/payment_oracle.py
delta=$base/scaffold-delta1
h3=$base/h3-baseline
test "$(okkama --version)" = "okkama 0.7.4"
test "$(sparrow --version)" = "sparrow 0.7.4"
{
    uname -srm
    grep -E '^(ID|VERSION_ID|DEBIAN_VERSION_FULL)=' /etc/os-release
    python3 --version
    bash --version | sed -n 1p
    tar --version | sed -n 1p
    sha256sum --version | sed -n 1p
    getconf GNU_LIBC_VERSION
    okkama env | awk -v root="$toolchain" '{i=index($0,root); if(i) print substr($0,1,i-1) "<toolchain>" substr($0,i+length(root)); else print}'
    sparrow --version
} > "$out/environment.txt"
python3 -m unittest discover -s tooling/payment -p test_payment.py -v 2>&1 | tee "$out/python-tests.txt"
mkdir "$out/fixtures" "$out/original"
for scenario in g01-baseline g02-delta1; do
    stage=baseline; [[ "$scenario" != g02-delta1 ]] || stage=delta1
    fixture="$base/fixtures/$scenario.jsonl"
    record="$out/fixtures/$scenario"
    python3 "$compare" input "$fixture" --stage "$stage" > "$record.input.jsonl"
    rc=0
    python3 "$oracle" "$record.input.jsonl" --stage "$stage" > "$record.oracle.jsonl" 2> "$record.stderr" || rc=$?
    printf '%s\n' "$rc" > "$record.exit"
    python3 "$compare" compare "$fixture" "$record.oracle.jsonl" --stage "$stage" --candidate-exit "$rc" | tee "$record.compare"
    test "$rc" = 0
    test ! -s "$record.stderr"
done
files=(implementations/okkama/{main,ledger,wire}.ok)
okkama fmt --check "${files[@]}"
okkama check "${files[@]}"
okkama build "${files[@]}" -o "$out/original/payment.spb"
sparrow check "$out/original/payment.spb"
for engine in 0 1; do
    name="$out/original/g01-$engine"; rc=0
    SPARROW_CORE_INTERPRET=$engine sparrow run "$out/original/payment.spb" < "$out/fixtures/g01-baseline.input.jsonl" > "$name.jsonl" 2> "$name.stderr" || rc=$?
    printf '%s\n' "$rc" > "$name.exit"
    python3 "$compare" compare "$base/fixtures/g01-baseline.jsonl" "$name.jsonl" --candidate-exit "$rc" | tee "$name.compare"
    test "$rc" = 0
    test ! -s "$name.stderr"
    printf '%s  %s\n' cc0c391bb9b888ca9c5cdb971bf68e23f96da67e06e2b5d58cdfb0a776124e8e "$name.jsonl" | sha256sum -c
done
# Upstream checked controls use ephemeral raw streams and print their verdicts.
sh "$delta/run.sh" | tee "$out/delta1-typed.txt"
sh "$delta/run-jsonl.sh" "$src" | tee "$out/delta1-jsonl.txt"
sh "$delta/run-observers.sh" | tee "$out/observer.txt"
# H3 has a separate checked-in comparator and fixture. Verify both unchanged.
cmp "$compare" "$h3/controls/payment_compare.py"
cmp "$base/fixtures/g01-baseline.jsonl" "$h3/controls/g01-baseline.jsonl"
bash "$h3/run.sh" "$toolchain" "$out/h3"
for arm in cap projection; do
    for engine in 0 1; do
        cmp "$out/original/g01-0.jsonl" "$out/h3/$arm-$engine.jsonl"
    done
done
