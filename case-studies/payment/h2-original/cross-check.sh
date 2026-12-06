#!/bin/sh
set -eu
[ "$#" -eq 5 ] || {
    echo 'usage: sh cross-check.sh toolchain official-baseline-src published-delta1-src oracle.py NEW-EVIDENCE-DIR' >&2
    exit 2
}
toolchain=$(cd "$1" && pwd)
baseline=$(cd "$2" && pwd)
delta=$(cd "$3" && pwd)
oracle=$(cd "$(dirname "$4")" && pwd)/$(basename "$4")
mkdir "$5"
out=$(cd "$5" && pwd)
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
printf '%s  %s\n' f1b48a7c651720b423f342d676d03a8e3ad466e6427cafe4fc5b5f62d4bae5b9 "$toolchain/bin/okkama" \
                   4e113ccf3ca2668f04c4dd302b8f608f9f1892d8b958f14626eda962dba09006 "$toolchain/bin/sparrow" \
    | sha256sum --status -c
for case_name in g01-baseline partial-full-only; do
    python3 controls/payment_compare.py input "controls/$case_name.jsonl" --stage baseline > "$out/$case_name.input.jsonl"
done
python3 "$oracle" "$out/partial-full-only.input.jsonl" --stage baseline \
    > "$out/partial-full-only.oracle.stdout" 2> "$out/partial-full-only.oracle.stderr"
python3 controls/payment_compare.py compare controls/partial-full-only.jsonl "$out/partial-full-only.oracle.stdout" --stage baseline --candidate-exit 0 \
    > "$out/partial-full-only.oracle.compare"
"$toolchain/bin/okkama" build "$baseline/main.ok" "$baseline/ledger.ok" "$baseline/wire.ok" -o "$tmp/original.spb"
"$toolchain/bin/sparrow" check "$tmp/original.spb"
"$toolchain/bin/okkama" build "$delta/arms/S.ok" "$delta/scaffold.ok" "$delta/jsonl/main.ok" "$delta/jsonl/ledger.ok" "$delta/jsonl/wire.ok" -o "$tmp/delta.spb"
"$toolchain/bin/sparrow" check "$tmp/delta.spb"
for mode in 0 1; do
    for fixture in g01-baseline partial-full-only; do
        original="$out/$fixture.previous-$mode"
        SPARROW_CORE_INTERPRET=$mode "$toolchain/bin/sparrow" run "$tmp/original.spb" < "$out/$fixture.input.jsonl" > "$original.stdout" 2> "$original.stderr"
        test ! -s "$original.stderr"
        cmp "evidence/$fixture.S-$mode.stdout" "$original.stdout"
        python3 controls/payment_compare.py compare "controls/$fixture.jsonl" "$original.stdout" --stage baseline --candidate-exit 0 > "$original.compare"
    done
    delta_out="$out/partial-full-only.delta1-$mode"
    SPARROW_CORE_INTERPRET=$mode "$toolchain/bin/sparrow" run "$tmp/delta.spb" < "$out/partial-full-only.input.jsonl" > "$delta_out.stdout" 2> "$delta_out.stderr"
    test ! -s "$delta_out.stderr"
    rc=0
    python3 controls/payment_compare.py compare controls/partial-full-only.jsonl "$delta_out.stdout" --stage baseline --candidate-exit 0 > "$delta_out.compare" 2>&1 || rc=$?
    test "$rc" -eq 1
    grep -F 'FAIL: step p02:' "$delta_out.compare"
done
