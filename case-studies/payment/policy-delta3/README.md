# Okkama F0 scaffold: matched public Δ1 controls

Status: matched public Δ1 candidate, not an F0 freeze and not a primary run.
This public payment fragment is independent of every evaluator-only case.
The original full-capture scaffold and the earlier five-language calibration
trees were not modified.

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

## Matched Δ1 requirements and validation

The two arms now support partial and final capture, refund eligibility after
full capture (and during partial refunds), refund amounts bounded by the
remaining refundable amount, partial and final refund, and expiry only
before any capture. Authorization totals survive expiry, capture and refund.
Only successful transitions replace the current immutable snapshot and
advance its event count. Entry recording remains before validation and
is not itself a domain event. Both arms share exactly the production-shaped
public JSONL adapter, common transport, recorder, and caller files.

- Stage-one caller, expected output and typed consumer bytes are unchanged.
  The original consumer is used only for authorized/captured observations;
  the new typed control asserts the intermediate/refunded phase and totals
  directly through the cap. The shared JSONL wire observes every Δ1 phase.
- A new matching public control checks first partial and then final capture,
  blocked early refund, partial and then final refund, blocked excess refund,
  and unchanged old snapshots. The same ordered pre-validation markers are
  visible for allowed and refused dispatches. Both typed controls pass each
  arm on both engines (eight cells total).
- The G02 JSONL driver routes the same typed core transitions, using the
  shared receipt replay and ordered timeline adapter. It suppresses trace
  printing so stdout is strictly JSONL; the typed controls above check the
  actual recorder. G02 covers cached zero-post failures, exact replay of a
  successful refund, and timeline ordering; the extra typed control covers
  actual partial refund. The known G01 fixture also passes, but arbitrary
  G01 inputs are not behaviorally identical to Δ1 (the partial-capture
  rule intentionally changed).

From the repository folder holding these files, with exact v0.7.4 on PATH:

```sh
sh run.sh
sh run-jsonl.sh /path/to/okkama-research
```

The second command regenerates input from the original fixtures using the
public comparator; no fixture was modified. On Linux x86-64 G01 matched
16/16 and G02 matched 15/15 in S/A × JIT/interpreter. Within each fixture,
all four raw stdout streams were byte-identical with empty stderr. The exact
G02 fixture SHA-256 is
`847d16b6864f3bac45f61ffa361ab6ce6036566e8dc353e819676f6a810c6061`.

These finite controls are not a formal equivalence proof over all inputs,
or an acceptance result for any concealed case. Final F0 still requires
freezing the exact candidate/caller/consumer set and toolchain manifest;
this folder supplies the runnable matched scaffold and public evidence only.

See [OBSERVERS.md](OBSERVERS.md) for the new exact typed observer and recorder controls.

See [R12.md](R12.md) for the public Δ3 policy substitution study.
