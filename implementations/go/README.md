# Go payment baseline (G01 calibration)

Go 1.25.0 (linux/amd64 verified); standard library only. Input and output are one JSON object per line. The adapter expects commands validated by the shared harness, not raw production requests. Domain failures go to stdout as ordinary responses; processing failures use stderr and nonzero exit status.

From the research repository root:

```sh
set -eu
export GOTOOLCHAIN=local
test "$(go env GOVERSION)" = go1.25.0
scratch=$(mktemp -d)
fixture=case-studies/payment/fixtures/g01-baseline.jsonl
go build -o "$scratch/payment-go" ./implementations/go/main.go
python3 tooling/payment/payment_compare.py input "$fixture" > "$scratch/in.jsonl"
status=0
"$scratch/payment-go" < "$scratch/in.jsonl" > "$scratch/out.jsonl" 2> "$scratch/stderr" || status=$?
python3 tooling/payment/payment_compare.py compare "$fixture" "$scratch/out.jsonl" --candidate-exit "$status"
```

The ledger is process-local, single-threaded, and does not provide production payments infrastructure. Successful and failed commands are replayed per payment and key. Timeline order is based on logical timestamp then ASCII key, not invocation order. G02/G03 and scored or timed workloads are intentionally not included here.
