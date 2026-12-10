#!/usr/bin/env bash
set -euo pipefail
d="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
t="$(realpath "${1:?pass official Okkama 0.7.4 Linux x86_64 root}")"
c="$t/bin/okkama"; s="$t/bin/sparrow"
printf '%s  %s\n' f1b48a7c651720b423f342d676d03a8e3ad466e6427cafe4fc5b5f62d4bae5b9 "$c" 4e113ccf3ca2668f04c4dd302b8f608f9f1892d8b958f14626eda962dba09006 "$s" | sha256sum -c
w="$(mktemp -d)"
trap 'rm -rf -- "$w"' EXIT
python3 -B "$d/model.py"
for input in "$d"/*.ok; do
 name="$(basename "$input" .ok)"
 case "$name" in selected_role|structural) expected=1;; *) expected=0;; esac
 "$c" check "$input"
 "$c" build "$input" -o "$w/program.spb"
 "$s" check "$w/program.spb"
 for mode in 0 1; do
  rc=0
  SPARROW_CORE_INTERPRET="$mode" "$s" run "$w/program.spb" > "$w/stdout" 2>"$w/stderr" || rc=$?
  test ! -s "$w/stdout" && test ! -s "$w/stderr" && test "$rc" = "$expected"
 done
 printf '%s: release check accepted; both engines exit %s\n' "$name" "$expected"
done
