#!/usr/bin/env bash
set -euo pipefail
d="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
base="$(realpath "${2:?pass case-studies/payment/h3-baseline}")"
tools="$(realpath "${1:?pass official Okkama 0.7.4 Linux x86_64 package root}")"
c="$tools/bin/okkama"
s="$tools/bin/sparrow"
w="$(mktemp -d)"
trap 'rm -rf -- "$w"' EXIT
export LC_ALL=C TZ=UTC
unset OKKAMA_STD OKKAMA_PATH OKKAMA_HOME OKKAMA_STDLIB_DIR OKKAMA_TRACE
unset SPARROW_CORE_STATS SPARROW_CORE_DUMP SPARROW_CORE_UNOPTIMIZED SPARROW_CORE_PLAIN
(cd "$base" && sha256sum -c SHA256SUMS >/dev/null)
(cd "$d" && sha256sum -c SHA256SUMS >/dev/null)
for case in h3r01 h3r02; do
 python3 -B "$d/gate/check_gate.py" "$tools" "$base/arms" "$d/$case/cap/ledger.ok" "$d/$case/projection/ledger.ok" > "$w/$case.receipt.json"
 cmp "$w/$case.receipt.json" "$d/gate/$case-receipt.json"
 for arm in cap projection; do
  for rev in before after; do
   x="$w/$case-$arm-$rev"
   cp -R "$base/arms/$arm" "$x"
   if [ "$rev" = after ]; then cp "$d/$case/$arm/ledger.ok" "$x/ledger.ok"; fi
   files=(main.ok ledger.ok wire.ok summary_consumer.ok timeline_consumer.ok membership_consumer.ok)
   (cd "$x"; "$c" fmt --check "${files[@]}"; "$c" check "${files[@]}"; "$c" build "${files[@]}" -o run.spb; "$s" check run.spb)
   for f in "$base/controls/g01-baseline.jsonl" "$d/$case/fixture.jsonl"; do
    name="$(basename "$f")"
    checker="$base/controls/payment_compare.py"
    python3 -B "$checker" input "$f" > "$w/input"
    for mode in 0 1; do
     SPARROW_CORE_INTERPRET="$mode" "$s" run "$x/run.spb" < "$w/input" > "$x/$name.$mode" 2>"$x/$name.$mode.err"
     test ! -s "$x/$name.$mode.err"
     python3 -B "$checker" compare "$f" "$x/$name.$mode" --candidate-exit 0
     cmp "$w/$case-cap-before/$name.0" "$x/$name.$mode"
    done
   done
   if [ "$case" = h3r01 ]; then
    if [ "$rev" = before ]; then fields=(captured); else fields=(captured_whole captured_tail); fi
   else fields=(journal); fi
   for field in "${fields[@]}"; do
    printf 'module h3r_visibility;\nimport "ledger" take Payment;\nmain() is int {\n    let payment = Payment("p", "k", 0, 101, true);\n    payment.%s;\n}\n' "$field" > "$x/direct.ok"
    if (cd "$x"; "$c" check direct.ok > direct.stdout 2> direct.stderr); then exit 1; fi
    test ! -s "$x/direct.stdout"
    grep -F "semantic error: Field \"$field\" of object \"Payment\" is private" "$x/direct.stderr"
   done
  done
 done
done
