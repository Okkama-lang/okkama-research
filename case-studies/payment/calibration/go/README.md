# Go Δ2 payment calibration (G01)

Start from the original G01 Go candidate. Apply the observation-boundary setup
patch first and verify the hash in `client-declaration.md`. The client calls a
read-only interface with summary, summaries, and timeline methods in both
snapshots. Apply the second patch to derive previously stored totals from
accepted movements; it changes only `main.go`. Declined authorization attempts
keep their timeline amount but do not contribute to the authorized balance.
Replay responses and observation semantics are unchanged. This is not a
timing, scoring or production-payments exercise.

Run from repository root with Go 1.25.0 and the published G01 implementation:

```sh
set -eu
r=$(pwd)
patches="$r/case-studies/payment/calibration/go"
f="$r/case-studies/payment/fixtures/g01-baseline.jsonl"
p="$r/tooling/payment/payment_compare.py"
tmp=$(mktemp -d)
d="$tmp/source"
mkdir -p "$d/baseline/implementations"
cp -R "$r/implementations/go" "$d/baseline/implementations/"
patch -d "$d/baseline" -p1 < "$patches/0001-go-observation-boundary.patch"
cp -R "$d/baseline" "$d/variant"
patch -d "$d/variant" -p1 < "$patches/0002-go-delta2-event-derived-totals.patch"
export GOTOOLCHAIN=local
test "$(go env GOVERSION)" = go1.25.0
cmp "$d/baseline/implementations/go/consumer.go" "$d/variant/implementations/go/consumer.go"
sha256sum "$d/baseline/implementations/go/consumer.go"
python3 "$p" input "$f" > "$tmp/in"
for tree in baseline variant; do
  go build -o "$tmp/$tree" "$d/$tree/implementations/go/"*.go
  rc=0
  "$tmp/$tree" < "$tmp/in" > "$tmp/$tree.out" 2> "$tmp/$tree.err" || rc=$?
  python3 "$p" compare "$f" "$tmp/$tree.out" --candidate-exit "$rc"
done
cmp "$tmp/baseline.out" "$tmp/variant.out"
```
