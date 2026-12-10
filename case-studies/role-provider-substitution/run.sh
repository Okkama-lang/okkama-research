#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
tools="$(realpath "${1:?pass the official Okkama v0.7.4 Linux x86_64 package root}")"
c="$tools/bin/okkama"
s="$tools/bin/sparrow"
export LC_ALL=C TZ=UTC
unset OKKAMA_STD OKKAMA_PATH OKKAMA_HOME OKKAMA_STDLIB_DIR OKKAMA_TRACE
unset SPARROW_CORE_STATS SPARROW_CORE_DUMP SPARROW_CORE_UNOPTIMIZED SPARROW_CORE_PLAIN
printf '%s  %s\n' \
 f1b48a7c651720b423f342d676d03a8e3ad466e6427cafe4fc5b5f62d4bae5b9 "$c" \
 4e113ccf3ca2668f04c4dd302b8f608f9f1892d8b958f14626eda962dba09006 "$s" | sha256sum --quiet -c
java -version 2>&1 | grep -Fq '21.0.13.1+2-1-deb13u1-Debian'
(cd "$root"; sha256sum --quiet -c SHA256SUMS)
w=$(mktemp -d)
trap 'rm -rf -- "$w"' EXIT
for provider in two three wrong bad; do
  od="$w/okkama-$provider"; jd="$w/java-$provider"
  mkdir "$od" "$jd"
  cp "$root"/okkama/base/* "$root"/okkama/"$provider"/provider.ok "$od"
  cp "$root"/java/base/* "$root"/java/"$provider"/Provider.java "$jd"
  for f in "$root"/okkama/base/*; do cmp "$f" "$od/$(basename "$f")"; done
  for f in "$root"/java/base/*; do cmp "$f" "$jd/$(basename "$f")"; done
  if [ "$provider" = wrong ]; then
    if (cd "$od"; "$c" check main.ok) >"$od/compile.out" 2>"$od/compile.err"; then exit 1; fi
    if (cd "$jd"; java "$root/java/Compile.java" Main.java Provider.java Billing.java RetryPolicy.java) >"$jd/compile.out" 2>"$jd/compile.err"; then exit 1; fi
    grep -F 'semantic error: No action "schedule" on object "Billing" accepts (Provider, int, int)' "$od/compile.err"
    grep -F 'Available: schedule(policy is RetryPolicy, ordinal is int, on is int)' "$od/compile.err"
    grep -F 'Provider cannot be converted to RetryPolicy' "$jd/compile.err"
    continue
  fi
  (cd "$od"; "$c" check main.ok; "$c" build main.ok -o run.spb; "$s" check run.spb)
  (cd "$jd"; java "$root/java/Compile.java" Main.java Provider.java Billing.java RetryPolicy.java; java Main) > "$jd/runtime.out" 2>"$jd/runtime.err"
  test ! -s "$jd/runtime.err"
  cmp "$root/expected-$provider.txt" "$jd/runtime.out"
  for mode in 0 1; do
    (cd "$od"; SPARROW_CORE_INTERPRET="$mode" "$s" run run.spb) >"$od/runtime.$mode.out" 2>"$od/runtime.$mode.err"
    test ! -s "$od/runtime.$mode.err"
    cmp "$jd/runtime.out" "$od/runtime.$mode.out"
  done
  if [ "$provider" = bad ]; then
    # A zero delay returns the same day instead of actual_day + 2.
    # It is representable under the interface but fails the Three behavior.
    if cmp -s "$root/expected-three.txt" "$jd/runtime.out"; then exit 1; fi
  fi
  printf '%s: Java, Okkama JIT and interpreter match expected output\n' "$provider"
done
