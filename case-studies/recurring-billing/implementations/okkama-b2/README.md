# Okkama recurring billing: B2 retry-policy candidate

Public-development calibration only. This branch extends the independently
written B1 candidate against the [pinned R13 domain contract][contract].
Earlier B0/B1 sources are untouched. Config selects B0/B1 with `single`,
or B2 with `retry3` or `retry2`. No Python oracle, other-language candidate,
or private payment-pilot case was used. B3 and later stages are out of scope.

## Composition and observable change

`collection.ok` defines the narrow `CollectionPolicy.after_failure(ordinal,
actual_day) -> RetryDecision` role. `main.ok` chooses a pure implementation
once per run. RetryThree and RetryTwo use the same domain types, invoice
engine, wire projection and fixture inputs; substitution changes only the
config selection. Policy sees neither storage nor global time. No hot swap.

- **`ledger.ok`** owns eligibility, state, idempotency, and due validation.
  Policy is called once only for a fresh accepted failure, including the
  terminal ordinal. Success, exact replay, request conflicts, unknown and
  terminal invoices, and not-yet-due attempts bypass it. A future valid due
  is accepted; a proposed day not later or past 10,000 exhausts. Time advance
  never collects.
- **`domain.ok`** owns immutable attempt history and due values. A successor
  appends one ordinal and preserves previous records as well as face amount,
  rates and segments. The preexisting invoice observer remains read-only:
  B2 may now return multiple attempt records and collectible due dates
  that differ from issue day. JSON field names, types and structure,
  subscription lifecycle, receipt replay and B1 proration remain unchanged.
- **`wire.ok`** maps invoice/attempt values, including explicit nulls, and
  reads the event's last attempt. It implements neither pricing nor policy.
- **`tests/guard-spy.ok`** injects a test-only implementation recording
  ordinal/actual-day calls. Its Atomic is only for capture in the test
  object, not used by any production policy. It shows a state/receipt check
  alone is insufficient to assess call count.

## Reproduce

From repository root, place this directory at
`case-studies/recurring-billing/implementations/okkama-b2/`; leave B0/B1 at
siblings `okkama` and `okkama-b1`. Put official Okkama and Sparrow 0.7.4 from
the same release archive on PATH. The flag checks exact Linux x86-64 binary
hashes, omit it only on another platform. The checker validates fixture
digests, formats and builds source, checks bytecode, records exit/stdout/
stderr and source/tool identities, and compares strict typed JSON including
array order. No runtime measurements are taken.

```sh
set -eu
d=case-studies/recurring-billing
b0="$d/implementations/okkama"
b1="$d/implementations/okkama-b1"
b2="$d/implementations/okkama-b2"
out=$(mktemp -d)
run() { name=$1; shift; python3 "$b2/check_b2.py" "$@" --verify-linux-amd64-pins --out "$out/$name"; }
run baseline-t5 t5 "$d/fixtures/t5-opening-replay.json" --source "$b0"
run b2-t5 t5 "$d/fixtures/t5-opening-replay.json"
cmp "$out/baseline-t5/jit.stdout" "$out/b2-t5/jit.stdout"
for suffix in a b c; do
  f=$(printf '%s\n' "$b1/fixtures/t1$suffix"-*.json)
  run "baseline-t1$suffix" "t1$suffix" "$f" --source "$b1"
  run "b2-t1$suffix" "t1$suffix" "$f"
  cmp "$out/baseline-t1$suffix/jit.stdout" "$out/b2-t1$suffix/jit.stdout"
done
for f in "$b2"/fixtures/t2*.json; do
  name=$(basename "$f" .json)
  run "$name" "$name" "$f"
done
(
  cd "$b2"
  okkama fmt --check tests/guard-spy.ok
  okkama check tests/guard-spy.ok domain.ok ledger.ok collection.ok
  okkama build tests/guard-spy.ok domain.ok ledger.ok collection.ok -o "$out/spy.spb"
  sparrow check "$out/spy.spb"
  for mode in 0 1; do
    SPARROW_CORE_INTERPRET="$mode" sparrow run "$out/spy.spb" > "$out/spy.$mode.stdout" 2> "$out/spy.$mode.stderr"
    test ! -s "$out/spy.$mode.stderr"
    grep -Fx 'PASS policy spy: 1@30 2@31 3@33 only' "$out/spy.$mode.stdout"
  done
  cmp "$out/spy.0.stdout" "$out/spy.1.stdout"
)
```

Source and fixture hashes are listed in [SHA256SUMS](SHA256SUMS).
The validated Linux x86-64 release archive SHA-256 is
`b1d3fcaadaf85dc36bd73bc78ff39e679734f57b3088e0902baf8ad4324150c2`.

| Control | Receipts per backend | Shared JIT/interpreter output SHA-256 |
| --- | ---: | --- |
| T2a Retry3 | 14 | `308d1647f58292dc099782e95c83cb2d38b408c4d09ee905b230e9ec8767d474` |
| T2a Retry2 | 14 | `d96f19fd31c654fb5e0e15c331409f87e9f364efc565f8e8c0ba430731a03d15` |
| T2b Early paid, each policy | 8 | `8ccac75398094477e7b115a1336a371073ab3a767d49a7ae4aa6c6012d8d32b9` |
| T2c Retry3 third failure exhausts | 10 | `249221ca8a28c2c9df59c0bbcabe3d3329b6eafab8d784fb8130dfaa05e9f6c5` |
| T2d Due at exactly 10,000 then exhausts | 8 | `9d9b5d7de4976ccbbc43acc60e1480ac8d315abf434170e59e3e8d2a8d06bc76` |

Both backends exited 0 with empty stderr for all rows. T2a uses identical
commands in both policies: failure day 35 sets due 36, failure late on
38 sets due 40 in Retry3 but exhausts Retry2, and the next day-40 success
is accepted only in Retry3. Replaying a refusal until now due still yields
its original refusal. Early success prevents any subsequent collection in
both policies. A due day equal to the inclusive horizon is valid; a second
failure at 10,000 cannot schedule 10,002. Service may already have ended.
The spy counted exactly three expected eligible failures; replay and
guard branches did not invoke the policy.

Old-vs-new regressions T5 and T1 a/b/c produced identical raw stdout
in all tested backends (12, 13, 7 and 5 receipts respectively). These
are pinned public controls, not exhaustive conformance, a ranked
comparison, or evidence about development time or maintainability.

[contract]: https://github.com/Okkama-lang/okkama-research/tree/9914c3c4e780d6a424d0347cbfbe4a10370e9b87/case-studies/recurring-billing
