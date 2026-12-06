# Okkama recurring billing: B1 proration candidate

Public-development calibration only. This branch extends the independently
written B0 candidate against the [pinned neutral R13 contract][contract];
no comparison oracle or private payment-pilot case was used. B0 sources
remain unchanged. The new executable accepts B0 or B1, both with the
`single` collection policy. B2 retry schedules, B3 historical rate selection,
real integrations, scoring and timings are out of scope.

## What changed

- **Contract:** a B1 switch is legal on an active interior day, starts the
  new rate that day, and leaves previous accrual days untouched. Opening-day
  replacement remains legal without a zero-length segment. Fresh repeated
  switch on that day fails, identical replay returns its first receipt,
  and altered payload with the same key is a conflict. B0 still rejects
  interior-day switches. Input/output record shapes and event vocabulary
  do not change; B1 invoices may now contain multiple ordered lines.
- **`domain.ok`:** immutable accrual lines capture their historical rate.
  A successor closes the prior nonempty segment when switching; renewal
  clears finished segments and starts the next cycle. An invoice owns
  its sealed lines and amount, computed as
  `int((sum(numerators)+15)/30)` using exact rational division and
  nonnegative integer truncation. No per-line rounding, binary float, or
  later price lookup.
- **`ledger.ok`:** one revision-controlled eligibility change and point
  of invoice construction; boundary ordering, cache key/receipt replay,
  and query paths retained.
- **`wire.ok`:** reads the sealed invoice's amount and lines for the same
  receipt schema. Does not calculate price.
- **`main.ok`:** accepts B1/single and selects the corresponding rule;
  raw ingress still belongs to the harness.

## Reproduce the pinned public cases

From the repository root, place this directory under
`case-studies/recurring-billing/implementations/okkama-b1`; keep the original
B0 at its sibling `okkama`. Put official Okkama and Sparrow 0.7.4 (same
package) on PATH. The flag checks the verified Linux x86-64 binary hashes;
omit the flag only on another platform. Each run stores source and tool
hashes, input, stdout, stderr, statuses and compiled artifact in a fresh
destination. The checker compares strict typed JSON with ordered arrays.

```sh
set -eu
d=case-studies/recurring-billing
b1="$d/implementations/okkama-b1"
b0="$d/implementations/okkama"
t5="$d/fixtures/t5-opening-replay.json"
out=$(mktemp -d)
run() { python3 "$b1/check_b1.py" "$@" --verify-linux-amd64-pins; }
run t5 "$t5" --source "$b0" --out "$out/b0-t5"
run t5 "$t5" --out "$out/b1-t5"
run t1a "$b1/fixtures/t1a-b1-proration.json" --out "$out/b1-t1a"
run t1b "$b1/fixtures/t1b-b1-rounding-trap.json" --out "$out/b1-t1b"
run t1c "$b1/fixtures/t1c-b0-interior-guard.json" --source "$b0" --out "$out/b0-t1c"
run t1c "$b1/fixtures/t1c-b0-interior-guard.json" --out "$out/b1-t1c"
cmp "$out/b0-t5/jit.stdout" "$out/b1-t5/jit.stdout"
cmp "$out/b0-t1c/jit.stdout" "$out/b1-t1c/jit.stdout"
```

All cases were source-checked, built, bytecode-verified and executed
with exit 0 and empty stderr on both Sparrow JIT and interpreter.
Within each row the two engines produced byte-identical stdout.

| Control and version | Exact receipts per mode | Stdout SHA-256 |
| --- | ---: | --- |
| T5 old B0 and new executable in B0 config | 12 | `1e6cc8de484525c18b0df346f9fedc5c5fdf3ec2a950819b3d73d40673ffb2af` |
| T1a B1 switch, replay/conflict, opening switch, sealed provenance | 13 | `6b53d366e86d5c4515adb8b440314ab5c5918ba40db521074b0beb2553e81dfe` |
| T1b B1 three one-unit segments (1 total, not 0) | 7 | `72c3c7c78074e65e5791131b0a0624acb396116d9605fc0e3eb41699415750a5` |
| T1c old and new executable in B0 config retain interior guard | 5 | `94ba5d03a8a31c7803f1639f43e5132d1be0be5f5498767f519c9634f569ac12` |

T1a hand-calculates 15015 + 30030 = 45045 numerator, rounded once to
1502. A later opening switch invoices only its new Basic rate (1001);
the previous immutable receipt remains 1502. T1b separates invoice-level
rounding from per-line rounding by making each exact line one-third.
T1c confirms an equivalent interior request is not retroactively made
valid under the old revision. Exact outputs do not establish exhaustive
B0/B1 conformance or a comparative result.

[contract]: https://github.com/Okkama-lang/okkama-research/tree/9914c3c4e780d6a424d0347cbfbe4a10370e9b87/case-studies/recurring-billing
