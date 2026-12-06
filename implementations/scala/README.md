# Scala 3 payment pilot — G01 calibration baseline

Domain logic uses enum ADTs and persistent maps and vectors. A ledger step
returns the next immutable ledger and an outcome; replay history stores the
typed write (excluding the correlation step) and its original outcome, even
when that outcome is a domain error. Payment state carries only the associated
totals for that variant. The JSON adapter is separate from the domain types.
It consumes the harness's prevalidated baseline commands and does not read
fixture expectations. JSON integers are within the protocol's exactly
representable range. The Python comparator is used only outside the candidate.

Pinned versions: Scala CLI 1.10.1, Scala 3.3.7, ujson 4.3.2; use a JDK 21.
No claim that these are the latest versions. From the repository root:

```sh
tool=tooling/payment/payment_compare.py
fixture=case-studies/payment/fixtures/g01-baseline.jsonl
tmp=$(mktemp -d)
python3 "$tool" input "$fixture" > "$tmp/input.jsonl"
status=0
scala-cli run implementations/scala --server=false -- "$tmp/input.jsonl" \
  > "$tmp/scala.jsonl" 2> "$tmp/scala.stderr" || status=$?
python3 "$tool" compare "$fixture" "$tmp/scala.jsonl" --candidate-exit "$status"
```

This candidate covers the baseline contract only, not the three evolution
changes, held-out fixtures, performance, or unvalidated input. The public
G01 trace is a calibration control, not a scored comparison.
