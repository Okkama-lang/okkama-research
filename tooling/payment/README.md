# Payment protocol tooling — calibration only

Dependency-free Python 3.8+. These scripts exercise the baseline draft against the
hand-derived G01 fixture. They also exercise Δ1 (partial operations) and Δ3 (policy substitution) via G02/G03.
They do not implement any of the five candidate languages or the scored harness. No benchmarks or research conclusions.

From the repository root:

```sh
python3 -m unittest discover -s tooling/payment -p 'test_*.py' -v
fixture=case-studies/payment/fixtures/g01-baseline.jsonl
tmp=$(mktemp -d)
python3 tooling/payment/payment_compare.py input "$fixture" > "$tmp/input.jsonl"
python3 tooling/payment/payment_oracle.py "$tmp/input.jsonl" > "$tmp/reference.jsonl"
rc=$?
python3 tooling/payment/payment_compare.py compare "$fixture" "$tmp/reference.jsonl" --candidate-exit "$rc"
```

For a candidate, replace the reference command with the adapter under test. Capture
its whole stdout and actual exit status; keep stderr and original input as separate
artifacts. The comparator checks observed output only, never launches a candidate,
and expects the harness to report timeouts as a nonzero exit. Externally malformed
inputs fail envelope validation before invoking a candidate. A valid domain error is
JSONL output, not a process failure.

Baseline is the default, and Δ2 reuses it. Add `--stage delta1` to all three
commands to use `g02-delta1.jsonl`. For G03 use
`--stage delta3 --policy per-refund-limit` with `g03-per-refund-limit.jsonl`, or
`--stage delta3 --policy allow-eligible` with `g03-allow-eligible.jsonl`.
These two G03 files have identical input traces and intentionally distinct
expectations. Δ3 requires explicit policy selection; the other stages reject it.
The only internal policy observation is a test callback, never a JSONL field.

The reference shares transport validation/serialization with the comparator but
takes only commands, not fixture expectations. It uses its own transition and replay
tables. G01–G03 are authored calibration controls, not held-out evidence. Only the
`summaries` array is an unordered set (duplicate payment IDs fail). The reference
intentionally emits that array in insertion order, which differs from G01. State
checks in the reference run after each command; external intermediate observations
are checked wherever the fixture explicitly queries them.

Protocol: `7e370a4168eef8ae38aeaf081697ae90454c1fc7`.
Unmodified G01: `ee2959ee0c339c5100393ff1ca887cb5f659122c`.

For a single-command adapter run with raw output and provenance capture, see
[run_calibration.py](run_calibration.py) and the [pre-score gate](calibration-provenance.md).
The [calibration checkpoint](calibration-checkpoint.md) lists observed candidate
checks, not comparative results.
