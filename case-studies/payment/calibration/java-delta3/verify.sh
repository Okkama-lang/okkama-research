#!/bin/sh
# From the repository root: sh verify.sh DEPENDENCY_DIRECTORY [REPOSITORY_ROOT]
set -eu
export LC_ALL=C
test "$#" -ge 1 && test "$#" -le 2 || { echo "usage: verify.sh DEPENDENCY_DIRECTORY [REPOSITORY_ROOT]" >&2; exit 2; }
src=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
deps=$(CDPATH= cd -- "$1" && pwd)
repo=${2:-.}
parent="$repo/implementations/java"
fixtures="$repo/case-studies/payment/fixtures"
tooling="$repo/tooling/payment/payment_compare.py"
java_bin=$(readlink -f "$(command -v java)")
java_home=${java_bin%/bin/java}
hash() { sha256sum -- "$1" | cut -d ' ' -f 1; }
fingerprint() { git hash-object "$1"; }
test "$(hash "$java_bin")" = 4b384afb65f3d79edb5b8d0a089e7d50073c954e7a0b2775fc4c47ca50355d70
test "$(hash "$java_home/lib/modules")" = 04c6a3549da9ce4b86d5c84c786709531dec5cb1f28389b719ec64bd75e023ac
test "$(fingerprint "$parent/Main.java")" = e43c0be345aac230691cf9d6bdc608039e2d445f
test "$(fingerprint "$parent/PaymentLedger.java")" = c871745a2dd3f816b1065cfb3d4753070b00d617
(cd "$deps"; sha256sum -c "$src/dependencies.sha256")
"$java_bin" -version
"$java_bin" -jar "$deps/ecj-3.39.0.jar" -version
cp="$deps/jackson-annotations-2.18.3.jar:$deps/jackson-core-2.18.3.jar:$deps/jackson-databind-2.18.3.jar"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
build() {
    stage=$1
    shift
    mkdir "$tmp/$stage"
    "$java_bin" -jar "$deps/ecj-3.39.0.jar" --release 21 -proc:none \
        -cp "$cp" -d "$tmp/$stage" "$@"
}
build baseline "$parent/Main.java" "$parent/PaymentLedger.java"
build delta1 "$src/delta1/Main.java" "$src/delta1/PaymentLedger.java"
build delta3 "$src"/src/*.java
"$java_bin" -cp "$tmp/delta3" PolicyTest
check() {
    classes=$1 tag=$2 fixture=$3 stage=$4 policy=${5:-}
    status=0
    python3 "$tooling" input "$fixture" --stage "$stage" ${policy:+--policy "$policy"} > "$tmp/$tag.in"
    "$java_bin" -cp "$tmp/$classes:$cp" Main ${policy:+--refund-policy "$policy"} \
        < "$tmp/$tag.in" > "$tmp/$tag.out" 2> "$tmp/$tag.err" || status=$?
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
"$java_bin" -cp "$tmp/delta3:$cp" Main --refund-policy allow-eligible \
    < "$tmp/g02-delta3.in" > "$tmp/g02-explicit.out" 2> "$tmp/g02-explicit.err"
test ! -s "$tmp/g02-explicit.err"
cmp "$tmp/g02-delta1.out" "$tmp/g02-explicit.out"
check delta3 g03-allow "$fixtures/g03-allow-eligible.jsonl" delta3 allow-eligible
check delta3 g03-limit "$fixtures/g03-per-refund-limit.jsonl" delta3 per-refund-limit
cmp "$tmp/g03-allow.in" "$tmp/g03-limit.in"
status=0
"$java_bin" -cp "$tmp/delta3:$cp" Main --refund-policy unknown \
    < "$tmp/g03-allow.in" > "$tmp/invalid.out" 2> "$tmp/invalid.err" || status=$?
test "$status" -eq 2
test ! -s "$tmp/invalid.out"
grep -Fx 'unknown refund policy: unknown' "$tmp/invalid.err" >/dev/null
(cd "$tmp"; sha256sum g0[123]-*.out g03-allow.in g03-limit.in)
