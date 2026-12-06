# Exact observers and independent trace stream

Public calibration only; not a freeze, an evaluator task, or a score.
Use exact Okkama/Sparrow v0.7.4 and Linux x86-64 as pinned in README.md.

The old typed `consumer.ok` is intentionally limited to its two original
states and remains byte-identical. Treat it as a legacy smoke probe only.
`exact-observer.ok` is a distinct typed consumer shared byte-for-byte across
S and A. It reads `Payment::Summary` without inspecting or storing the
representation, matches all seven states exhaustively, and emits the same
state, authorization, capture, refund and snapshot-event fields for each
observed value. The caller uses separate nominal HistoricalReading,
CurrentReading and OutcomeReading roles, even when backed by the same
implementation. Historical and designated-current observations are labeled
separately. A delivered outcome contains the corresponding exact snapshot;
a refused outcome records its reason only. Neither observer publishes to
a registry, appends a transition, nor proves durability.

Each arm's unchanged transition source invokes the recorder as its first
statement, ahead of any guard. It receives only a caller-supplied label and
updates no payment value or policy. The legacy constructor routes marks to
stdout or suppresses them as before. The separate diagnostic mode writes
the same attempt labels to stderr regardless of whether stdout labels are
visible, so the muted stdout is not confused with an uninstrumented run.
`run-observers.sh` verifies exact interleaving of dispatch/result
observations in visible stdout, exact attempted-label order/count in both
stderr streams, and equality of all domain lines after removing visible
dispatch markers. The handcrafted control exercises eight attempts
(capture, expiry, refund; success, invalid amount, invalid state and
exceeds remaining). It also covers rendering all seven staged states.
The test records entry to actions actually called; it makes no statement
about commands rejected or replayed before action dispatch.

Run from this directory:

```sh
sh run-observers.sh
sh run.sh
sh run-jsonl.sh /path/to/okkama-research
```

All eight observer cells (two arms × two engines × two presentation
modes) passed, as did eight old typed-control cells. The original fixtures
passed on all four arm/engine cells (G01 16/16, G02 15/15 each). The JSONL
gateway does not enable diagnostic mode. Old arms, smoke/Δ1 controls and
goldens, and consumer source compare byte-for-byte with the previous
public scaffold. This checks transparency of the presentation switch on
the matched synthetic trace with functioning output sinks, not all inputs
or I/O failure: stdio itself can fail and stderr is not a ledger event.

| File | SHA-256 |
| --- | --- |
| exact-observer.ok | 4f33bc138a396c9f0e3363128144716d0da9cf1da0c1fac4f6d9ddf88c566c4a |
| scaffold.ok | cc64a24f39c39282f83f9344492aa5b146667b5ba8ed5f24c78ca2a6f1d3e962 |
| consumer.ok | 3acc899b2f4b4187064b20d00ebbebd0c9bdd55e3bb373cbe902501bd3e7cafb |
| controls/observe.ok | d6a59e6e12ae276d9e1c9efca335a9246d8ab74cffe3c5f57ce845388c5daf96 |
| controls/observer-visible.expected | 728b8d571d8f7fa81097a40f0db26bfcd7e43b15643012b3a62bb6c386bdf555 |
| controls/observer-recorded.expected | 4f4af295d744d5ba5437d48a104aae4a7ee7ee7455f2e845bd4829d214106621 |
| run-observers.sh | 30c9bb6b3a86ec1b20e4debfd013f0000000fc02bcf4334d8685e311026828ec |
