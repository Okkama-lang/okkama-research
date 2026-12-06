# Java 21 baseline adapter

This is an independently implemented baseline for Research 01, using Java records
for immutable domain values, sealed command/outcome hierarchies, and exhaustive
pattern switches. The ledger owns mutable payment, event, and idempotency
indexes behind a serial interface. Its write-transition function is pure: it
returns either a rejection or an immutable next state plus its event. Source
layout leaves Jackson outside the domain model. No fixture or oracle is read by
the candidate. This is not a Δ1/Δ2/Δ3 candidate, compiler guarantee, or benchmark.

## Reproduce G01

Linux instructions, from the research repository root. Needs Java 21, curl,
sha256sum and Python 3; no Maven CLI or javac is required. Dependencies are
fetched from Maven Central, then checked against the pinned archive digests
before use. The baseline uses Eclipse ECJ 3.39.0 targeting Java release 21
(no preview and no annotation processing), plus Jackson 2.18.3 for JSONL.

```sh
set -eu
work=$(mktemp -d)
adapter=implementations/java
fixture=case-studies/payment/fixtures/g01-baseline.jsonl
sh "$adapter/build.sh" "$work/build"
python3 tooling/payment/payment_compare.py input "$fixture" > "$work/input.jsonl"
status=0
sh "$adapter/run.sh" "$work/build" < "$work/input.jsonl" \
  > "$work/output.jsonl" 2> "$work/stderr.txt" || status=$?
python3 tooling/payment/payment_compare.py compare "$fixture" "$work/output.jsonl" \
  --candidate-exit "$status"
```

Calibration passed all 16 responses at fixture SHA-256
`72a4a961709c0844bccf68f1e55ba8c7d65e4726a6fb2ef1208113b83a18feb0`
on Debian 13 Linux x86-64, CPython 3.12.16 and OpenJDK
`21.0.13.1+2-1-deb13u1-Debian` (runtime; ECJ v20240820-0604 is the compiler).
The comparison is semantic, not byte-for-byte; summaries can appear in
insertion order. Malformed envelopes are checked by the harness. A
matching build made with OpenJDK javac, a scored run, independent idiom review,
and runtime measurements are not claimed.
