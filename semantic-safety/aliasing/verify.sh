#!/usr/bin/env bash
# Use the official Linux x86-64 Okkama/Sparrow v0.7.4 pair on PATH.
set -euo pipefail
export LC_ALL=C
cd -- "$(dirname -- "$0")"
case "${1:-}" in --java) check_java=1;; '') check_java=0;; *) exit 2;; esac
[[ $# -le 1 ]]
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
hash() { sha256sum -- "$1" | cut -d ' ' -f 1; }
[[ $(okkama --version) = 'okkama 0.7.4' ]]
[[ $(sparrow --version) = 'sparrow 0.7.4' ]]
[[ $(hash "$(command -v okkama)") = f1b48a7c651720b423f342d676d03a8e3ad466e6427cafe4fc5b5f62d4bae5b9 ]]
[[ $(hash "$(command -v sparrow)") = 4e113ccf3ca2668f04c4dd302b8f608f9f1892d8b958f14626eda962dba09006 ]]
for topic in alias array map; do
    okkama fmt --check "cases/$topic-good.ok"
    okkama check "cases/$topic-good.ok"
    okkama build "cases/$topic-good.ok" -o "$temp/$topic.spb"
    sparrow check "$temp/$topic.spb"
    for mode in 0 1; do
        SPARROW_CORE_INTERPRET=$mode sparrow run "$temp/$topic.spb" >"$temp/out" 2>"$temp/err"
        cmp "expected/$topic.stdout" "$temp/out"
        [[ ! -s "$temp/err" ]]
    done
    rc=0
    okkama check "cases/$topic-bad.ok" >"$temp/out" 2>"$temp/err" || rc=$?
    [[ $rc = 1 && ! -s "$temp/out" ]]
    cmp "expected/$topic.stderr" "$temp/err"
    printf 'PASS Okkama %s: targeted rejection and matching JIT/interpreter control\n' "$topic"
done
if ((check_java)); then
    java -version >&2
    java comparators/alias-good.java >"$temp/out" 2>"$temp/err"
    cmp expected/alias.stdout "$temp/out"
    [[ ! -s "$temp/err" ]]
    rc=0
    java comparators/alias-bad.java >"$temp/out" 2>"$temp/err" || rc=$?
    [[ $rc = 1 && ! -s "$temp/out" ]]
    grep -Fx 'comparators/alias-bad.java:8: error: cannot assign a value to final variable value' "$temp/err"
    grep -Fx '1 error' "$temp/err"
    for topic in array map; do
        java "comparators/$topic.java" >"$temp/out" 2>"$temp/err"
        cmp "expected/java-$topic.stdout" "$temp/out"
        [[ ! -s "$temp/err" ]]
    done
    echo 'PASS Java: record exclusion, a mutable native array, and unmodifiable list/map controls'
fi
