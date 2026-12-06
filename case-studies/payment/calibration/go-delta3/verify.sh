#!/bin/sh
# From the repository root, sh case-studies/payment/calibration/go-delta3/verify.sh
set -eu
export GOTOOLCHAIN=local CGO_ENABLED=0 GOPROXY=off GOSUMDB=off
test "$(go env GOVERSION)" = go1.25.0
root=${1:-.}
sources=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
baseline="$root/case-studies/payment/calibration/go-delta1/main.go"
fixtures="$root/case-studies/payment/fixtures"
tooling="$root/tooling/payment/payment_compare.py"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
go test "$sources/main.go" "$sources/cli.go" "$sources/policy.go" \
    "$sources/main_test.go" "$sources/policy_test.go"
go build -trimpath -o "$tmp/delta3" "$sources/main.go" "$sources/cli.go" "$sources/policy.go"
go build -trimpath -o "$tmp/delta1" "$baseline"
check() {
    exe=$1 tag=$2 fixture=$3 stage=$4 policy=${5:-}
    status=0
    python3 "$tooling" input "$fixture" --stage "$stage" ${policy:+--policy "$policy"} > "$tmp/$tag.in"
    if [ -n "$policy" ]; then
        "$exe" --refund-policy "$policy" < "$tmp/$tag.in" > "$tmp/$tag.out" 2> "$tmp/$tag.err" || status=$?
    else
        "$exe" < "$tmp/$tag.in" > "$tmp/$tag.out" 2> "$tmp/$tag.err" || status=$?
    fi
    python3 "$tooling" compare "$fixture" "$tmp/$tag.out" --stage "$stage" ${policy:+--policy "$policy"} \
        --candidate-exit "$status"
    test ! -s "$tmp/$tag.err"
}
check "$tmp/delta1" parent "$fixtures/g02-delta1.jsonl" delta1
check "$tmp/delta3" default "$fixtures/g02-delta1.jsonl" delta1
cmp "$tmp/parent.out" "$tmp/default.out"
"$tmp/delta3" --refund-policy allow-eligible < "$tmp/default.in" > "$tmp/explicit.out"
cmp "$tmp/parent.out" "$tmp/explicit.out"
check "$tmp/delta3" allow "$fixtures/g03-allow-eligible.jsonl" delta3 allow-eligible
check "$tmp/delta3" limit "$fixtures/g03-per-refund-limit.jsonl" delta3 per-refund-limit
cmp "$tmp/allow.in" "$tmp/limit.in"
status=0
"$tmp/delta3" --refund-policy unknown < "$tmp/allow.in" > "$tmp/invalid.out" 2> "$tmp/invalid.err" || status=$?
test "$status" -eq 2
test ! -s "$tmp/invalid.out"
grep -Fx 'unknown refund policy "unknown"' "$tmp/invalid.err" >/dev/null
(cd "$tmp"; sha256sum parent.out default.out explicit.out allow.in limit.in allow.out limit.out)
