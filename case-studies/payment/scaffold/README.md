# Okkama F0 scaffold: public controls only

Status: stage one candidate scaffold, not F0 frozen and not a primary run.
This public payment fragment is independent of every evaluator-only case.
It uses the original full-capture rule for now. It does not replace the
five-language JSONL ledger.

- **Fixture:** `Fixture.reset()` produces the baseline immutable authorized
  snapshot (100 authorized, 0 captured, one synthetic event). Reset after
  replacing a caller's current value yields the original observation. The
  factory holds no prior alias, effect or registry.
- **Transport:** `Transport<T>` returns a plain T and an entire
  `Outcome<T>` unchanged, respectively. It owns no current pointer, does
  no guard or validation, and creates no exclusivity rule. The public
  control checks an int as well as a Payment; a successful successor may
  pass its result through transport as an ordinary use. Passing a value is
  not a commitment to publish it.
- **Observations:** `consumer.ok` is the same typed file in both arms. It
  has distinct historical and designated-current observers, and reports
  delivered/refused outcomes separately. It reads a nominal cap, not
  storage. Its “current” line labels a designated snapshot; it does not
  prove persistence, global identity, rollback, or durability.
- **Dispatch:** each arm calls the same recorder exactly once at the entry
  to capture, before evaluating any validation. The recorder synchronously
  prints a marker with a supplied label; it does not branch on business
  inputs, reject, retry, or influence the guard. On an authorized snapshot
  the smoke case performs one successful dispatch and one failing dispatch;
  both produce markers, while only the first returns a replacement.
  The recorder is an observable harness effect, not a ledger event.
- **Arms:** S and A expose the same snapshot observations and take the same
  caller, common files, guard order and observer. Only the return declaration
  and construction differ: staged successor vs direct immutable allocation.
  Their logs match on the public success and rejection controls.

## Reproduce

Use the repository's [official Linux x86-64 Okkama v0.7.4 package](https://github.com/Okkama-lang/okkama/releases/tag/v0.7.4)
(source revision `ff74aa0aaf2ef922e3928179ca26634ef4c72faf`). The
calibration package pin is SHA-256
`b1d3fcaadaf85dc36bd73bc78ff39e679734f57b3088e0902baf8ad4324150c2`.
Put the matching `okkama` and `sparrow` pair on PATH. From this directory:

```sh
sh run.sh
sha256sum consumer.ok controls/smoke.ok controls/smoke.expected
```

The runner uses the same inputs for both arms, checks source and formatting,
builds and verifies bytecode, then compares exact expected observations
under JIT and interpreter. On Linux x86-64 all four arm/engine combinations
matched. The executable retains no experiment artifacts on exit. The
consumer SHA-256 of this calibration is
`3acc899b2f4b4187064b20d00ebbebd0c9bdd55e3bb373cbe902501bd3e7cafb`.

## Still required before a prospective scored freeze

These controls do not establish matched partial capture/refund (Δ1). A
separate matched change must introduce the shared Δ1 state and eligibility
rules without mutating either observer or weakening the baseline. Isolate that
delta from experiment edits; validate equal dispatch order, guards and
observable behavior with public controls before freezing. Also freeze the
exact caller/candidate/consumer set and toolchain manifest; checks here cover
only this public scaffold. Do not infer the meaning, coverage or outcome of
any concealed evaluator task from these controls.
