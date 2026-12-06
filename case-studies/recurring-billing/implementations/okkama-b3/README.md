# Okkama recurring billing: B3 historical-rate candidate

Public, unscored development calibration of the [pinned R13 neutral
contract][contract]. Okkama B0–B2 trees are untouched. This candidate
uses Okkama/Sparrow 0.7.4 and no other implementation or oracle source.
It does not contact a payment provider or operate on real data.

## Contract and changed components

- **`catalog.ok`**: immutable catalog selects the latest version whose
  effective day is no later than the explicit selection day. It distinguishes
  an unknown plan from a known plan whose first rate is still in the future.
  The shared ingress contract requires distinct increasing effective days
  and no withdrawal or gaps after first availability.
- **`main.ok`**: maps all config versions and accepts B3 with Retry3 or
  Retry2. The catalog is fixed for the entire run. Earlier config revisions
  keep their own rules and fixtures; no implicit upgrade to B3.
- **`ledger.ok` / `domain.ok`**: accepted start/switch selects using the
  actual operation day. Trial signup confirms a plan is available but does
  not quote its price; trial conversion reselects. Opening or renewing a
  paid cycle selects at the actual boundary, not the later advance target.
  Selected immutable rates stay on each accrual segment; switching among
  eligible plans closes the old segment. The old cycle seals before a new
  cycle takes its fresh version. Cancellation, clock/event ordering,
  key replay and pricing arithmetic are unchanged.
- **`wire.ok` / `collection.ok`**: byte-unchanged from B2. Returned invoice,
  subscription and event shapes have not changed. No runtime policy
  changes; Retry3/Retry2 remain pure implementations selected at composition.
  A lookup preserves historical invoice and attempt records without
  consulting the live selection for their pricing.

## Reproduce

From repository root, place this directory under
`case-studies/recurring-billing/implementations/okkama-b3` and preserve the
earlier implementations at their sibling directories. Put official Okkama
and Sparrow 0.7.4 from the same package on PATH. The flag checks exact Linux
x86-64 binary hashes; omit only on another platform. The checker requires
pinned fixture bytes, records tool/source digests and raw process evidence,
and compares all typed JSON receipt fields and array order.

```bash
set -eu
d=case-studies/recurring-billing
base="$d/implementations"
b3="$base/okkama-b3"
out=$(mktemp -d)
run() { local label=$1; shift; python3 "$b3/check_b3.py" "$@" --verify-linux-amd64-pins --out "$out/$label"; }
compare() { local label=$1; cmp "$out/baseline-$label/jit.stdout" "$out/b3-$label/jit.stdout"; }
run baseline-t5 t5 "$d/fixtures/t5-opening-replay.json" --source "$base/okkama"
run b3-t5 t5 "$d/fixtures/t5-opening-replay.json"
compare t5
for suffix in a b c; do
  f=$(printf '%s\n' "$base/okkama-b1/fixtures/t1$suffix"-*.json)
  run "baseline-t1$suffix" "t1$suffix" "$f" --source "$base/okkama-b1"
  run "b3-t1$suffix" "t1$suffix" "$f"
  compare "t1$suffix"
done
for f in "$base/okkama-b2"/fixtures/t2*.json; do
  name=$(basename "$f" .json)
  run "baseline-$name" "$name" "$f" --source "$base/okkama-b2"
  run "b3-$name" "$name" "$f"
  compare "$name"
done
for f in "$b3"/fixtures/t*.json; do
  name=$(basename "$f" .json)
  run "$name" "$name" "$f"
done
(
  cd "$b3"
  okkama fmt --check tests/guard-spy.ok
  okkama check tests/guard-spy.ok domain.ok ledger.ok collection.ok catalog.ok
  okkama build tests/guard-spy.ok domain.ok ledger.ok collection.ok catalog.ok -o "$out/spy.spb"
  sparrow check "$out/spy.spb"
  for mode in 0 1; do
    SPARROW_CORE_INTERPRET="$mode" sparrow run "$out/spy.spb" > "$out/spy.$mode.stdout" 2> "$out/spy.$mode.stderr"
    test ! -s "$out/spy.$mode.stderr"
    grep -Fx 'PASS policy spy: 1@30 2@31 3@33 only' "$out/spy.$mode.stdout"
  done
  cmp "$out/spy.0.stdout" "$out/spy.1.stdout"
)
```

B0/B1 regressions `T5, T1a/b/c` and all six B2 controls ran byte-for-byte
equal to their original source builds on both modes (99 receipts for each
new-mode regression batch), using each fixture's exact original revision and
policy. The new fixtures explicitly set B3/Retry3; they are not comparisons
against other revisions given different requirements.

| B3 control | Receipts per backend | Shared JIT/interpreter output SHA-256 |
| --- | ---: | --- |
| T3 sealed rates, cancellation/resume, old receipt replay and retry | 21 | `bbe5e2079e58048e76dbe0fbe252f95f7e6c72243fee56f7d99845ec9d41710d` |
| T6a trial conversion, unknown vs not-yet-available and cached refusal | 9 | `f3997c121f00172e290d09eae3a152a02fc4171e4a8219278de9e7ecc352ca75` |
| T6b switch on effective date, same-plan guard and boundary vs jump | 14 | `b379ecb75808923bc6c8898fad78cd909ec460b0ede4fb91b0bb8d6334d990a4` |

Both backends exited 0 with empty stderr for all rows. T3 preserves invoices
1502/2002/2401/2401 and the original segment versions after a price increase;
a late failure and successful retry on the 1502 invoice do not reprice it.
T6a starts a trial at day 36 under the available p1, converts on day 41 to p2,
after its day-40 effective date but before p3 on day 42, even when the clock
jumps to 44. T6b after a cached future-plan refusal switches on the first
effective day, then a later jump to 67 selects f2 at boundary 65, not f3
effective 66. Both prior segment versions and the sealed amount 2467 remain.
The isolated guard spy still observes only eligible failure ordinals/days.

[SHA256SUMS](SHA256SUMS) pins source and fixtures. Raw receipts, manifests
and compiler diagnostics are produced locally by the commands. These finite
controls do not establish exhaustive conformance, cross-language results,
timing or maintainability. No real services, providers, async billing,
catalog hot edits, timezone accounting or tax behavior are covered.

[contract]: https://github.com/Okkama-lang/okkama-research/tree/9914c3c4e780d6a424d0347cbfbe4a10370e9b87/case-studies/recurring-billing
