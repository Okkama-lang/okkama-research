#!/usr/bin/env bash
# Run with matching Okkama/Sparrow on PATH. Optional ECJ 3.39.0 JAR.
set -euo pipefail
export LC_ALL=C
cd -- "$(dirname -- "$0")"
[[ $# -le 1 ]] || { echo "Usage: bash verify.sh [ECJ_JAR_ABSOLUTE_PATH]" >&2; exit 2; }
ecj=${1:-}
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
hash() { sha256sum -- "$1" | cut -d ' ' -f 1; }
expect() { [[ "$1" == "$2" ]] || { printf 'Expected [%s], got [%s]\n' "$1" "$2" >&2; exit 1; }; }
expect 'okkama 0.7.4' "$(okkama --version)"
expect 'sparrow 0.7.4' "$(sparrow --version)"
expect f1b48a7c651720b423f342d676d03a8e3ad466e6427cafe4fc5b5f62d4bae5b9 "$(hash "$(command -v okkama)")"
expect 4e113ccf3ca2668f04c4dd302b8f608f9f1892d8b958f14626eda962dba09006 "$(hash "$(command -v sparrow)")"
if [[ -n $ecj ]]; then
    expect 01f5a92ac19bb2b3bf85e295a68f2c73c264369109158b566ce9b490af982948 "$(hash "$ecj")"
    java -version >&2
fi
topics=(conversion immutable match)
values=(2 3 1)
diagnostics=(
    $'cases/conversion-bad.ok:14:22: semantic error: No action "units" on object "Amount" accepts (float)\nAvailable: units(value is int)'
    'cases/immutable-bad.ok:11:9: semantic error: Fields can be bound only in constructors'
    'cases/match-bad.ok:11:9: semantic error: match over enum `Delivery` does not cover sent, so it has no value here; add the cases or an `else` branch'
)
java_diagnostics=(
    'The method units(int) in the type Example is not applicable for the arguments (double)'
    'The final field Example.Counter.value cannot be assigned'
    'A Switch expression should cover all possible values'
)
for i in "${!topics[@]}"; do
    topic=${topics[$i]}
    okkama fmt --check "cases/$topic-good.ok" "cases/$topic-bad.ok"
    okkama check "cases/$topic-good.ok"
    okkama build "cases/$topic-good.ok" -o "$scratch/$topic.spb"
    sparrow check "$scratch/$topic.spb"
    for mode in 0 1; do
        SPARROW_CORE_INTERPRET=$mode sparrow run "$scratch/$topic.spb" >"$scratch/out" 2>"$scratch/err"
        printf '%s\n' "${values[$i]}" | cmp - "$scratch/out"
        [[ ! -s "$scratch/err" ]]
    done
    rc=0
    okkama check "cases/$topic-bad.ok" >"$scratch/out" 2>"$scratch/err" || rc=$?
    expect 1 "$rc"
    [[ ! -s "$scratch/out" ]]
    printf '%s\n' "${diagnostics[$i]}" | cmp - "$scratch/err"
    printf 'PASS Okkama %s (targeted exclusion; both controls)\n' "$topic"
    if [[ -n $ecj ]]; then
        mkdir -- "$scratch/$topic-java"
        java -jar "$ecj" --release 21 -proc:none -d "$scratch/$topic-java" "comparators/$topic-good.java"
        java -cp "$scratch/$topic-java" Example >"$scratch/out" 2>"$scratch/err"
        printf '%s\n' "${values[$i]}" | cmp - "$scratch/out"
        [[ ! -s "$scratch/err" ]]
        rc=0
        java -jar "$ecj" --release 21 -proc:none -d "$scratch/$topic-java" "comparators/$topic-bad.java" >"$scratch/out" 2>"$scratch/err" || rc=$?
        expect 255 "$rc"
        grep -Fx -- "${java_diagnostics[$i]}" "$scratch/err" >/dev/null
        grep -Fx -- '1 problem (1 error)' "$scratch/err" >/dev/null
        printf 'PASS Java %s (equivalent exclusion in this case)\n' "$topic"
    fi
done
