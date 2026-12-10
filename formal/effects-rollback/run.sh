#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
here="$PWD"
tool="$(realpath "${1:?pass official Linux x86_64 package root}")"
export LC_ALL=C TZ=UTC PYTHONDONTWRITEBYTECODE=1
unset OKKAMA_STD OKKAMA_PATH OKKAMA_HOME OKKAMA_TRACE SPARROW_CORE_STATS SPARROW_CORE_DUMP SPARROW_CORE_UNOPTIMIZED SPARROW_CORE_PLAIN
test "$(uname -s)/$(uname -m)" = Linux/x86_64
printf '%s  %s\n' \
 f1b48a7c651720b423f342d676d03a8e3ad466e6427cafe4fc5b5f62d4bae5b9 "$tool/bin/okkama" \
 4e113ccf3ca2668f04c4dd302b8f608f9f1892d8b958f14626eda962dba09006 "$tool/bin/sparrow" | sha256sum -c
test "$("$tool/bin/okkama" --version)" = "okkama 0.7.4"
test "$("$tool/bin/sparrow" --version)" = "sparrow 0.7.4"
sha256sum -c INPUTS.sha256
out="$(mktemp -d)"
trap 'rm -rf -- "$out"' EXIT
python3 -B "$here/model.py"
"$tool/bin/okkama" fmt --check "$here/witness.ok"
"$tool/bin/okkama" check "$here/witness.ok"
"$tool/bin/okkama" build "$here/witness.ok" -o "$out/witness.spb"
"$tool/bin/sparrow" check "$out/witness.spb"
for mode in 0 1; do
  SPARROW_CORE_INTERPRET="$mode" "$tool/bin/sparrow" run "$out/witness.spb" > "$out/result" 2> "$out/stderr"
  test ! -s "$out/stderr"
  cmp "$out/result" "$here/expected.txt"
  echo "PASS: released-language witness, SPARROW_CORE_INTERPRET=$mode"
done
