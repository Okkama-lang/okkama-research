# Rust Δ1 and Δ3 · typed postings and a selectable policy

Unscored public development comparator based on the [published Rust G01
adapter](https://github.com/Okkama-lang/okkama-research/tree/06b8b34a7d510675f64c4c9eac856d78af0ad66d/implementations/rust).
The inherited borrowed summary, chronology, typed command, and replay
contracts are unchanged. Separate snapshots are in `delta1/` and `src/`.

- **Δ1:** new partial capture and refund states and stored totals.
  A distinct `Posting` enum describes accepted movement kinds such as
  `captured` or `refunded`, whereas `State` describes the aggregate.
  Guards run before a mutation of the locally owned in-memory payment.
  The replay table preserves both accepted and rejected outcomes under the
  original payment/key and request fingerprint.
- **Δ3 setup:** an ordinary Rust `RefundPolicy` trait is generic over the
  ledger's injected policy and receives only the eligible amount. The engine
  owns existence/state/amount/remaining guards, state mutation and replay.
  Policy is called only after those guards and only for fresh requests.
- **Substitution:** both cases run the same binary. The CLI composition
  selects allow-eligible (default) or a 30-unit per-refund limit. The enum
  chooses a launch configuration at runtime; no engine, interface, client or
  source edit is necessary when switching between the two supplied policies.
  Setup relative to Δ1 did change the engine and composition. Neither
  supplied policy captures state or performs effects, but the trait's
  signature alone cannot enforce general purity. A test-only spy with
  `RefCell` tracks eligible policy calls without appearing in production
  JSON or changing an idempotency key.

## Reproduce

From repository root, install the package at
`case-studies/payment/calibration/rust-delta3/`. Use the Rust 1.89.0
x86-64 Linux toolchain (`29483883eed69d5fb4db01964cdf2af4d86e9cb2`,
LLVM 20.1.7), Cargo, Git and Python 3. Both snapshots retain the
published Cargo manifest and exact `Cargo.lock` with SHA-256
`3f209ad027e7dbf2801aab8a16223892a051da04535e162cf449786d0b8cbf78`,
including serde 1.0.219 and serde_json 1.0.143. If the dependencies are
not cached, prefetch exactly the locked versions once from the public
registry. Verification then builds and tests offline.

```sh
cargo +1.89.0 fetch --locked --manifest-path implementations/rust/Cargo.toml
sh case-studies/payment/calibration/rust-delta3/verify.sh
```

The verifier checks the original G01 source IDs, toolchain version and
identical lock files; then builds the three binaries separately and saves
each executable in its own scratch location before exercising the next
snapshot. It compares all canonical responses and checks actual exit codes,
stderr, byte equality of the unaffected controls, identical policy inputs,
and invalid configuration (exit 2, no stdout). The spy checks `[31, 30]`
under both policy choices and checks target guard errors and exact
accepted/rejected replays, changed-payload conflicts and final event counts.
No external payment is made. This is not a measurement of runtime or a
claim of general superiority or maintainability.

## Observed controls

| Control | Result |
| --- | --- |
| G01 pinned baseline, Δ1 and Δ3 default | 16/16 each, byte-identical stdout SHA-256 `cc0c391bb9b888ca9c5cdb971bf68e23f96da67e06e2b5d58cdfb0a776124e8e`. |
| G02 Δ1 vs Δ3 default and explicit allow | 15/15 each, byte-identical stdout SHA-256 `16cbb49295f22e1baf40e8133a55120bbf3e2ca152fd8108754f8757b634a260`. |
| G03 allow and 30-unit limit | 11/11 each on identical input SHA-256 `2125fb487e5857ce43090440e9310d726550f965218db8ea7d4f030b4f18c13a`. Allow output SHA-256 `73dbb00b9de22893e4927dd715a69407de91ee6d503baed2b74dccdb26c6e21a`, refunded 61. Limit output SHA-256 `04c4a45ecd1b9860a1098b33e6aebca43ce9efccf17dae1a01ab1010557ca41c`, refunded 30. |

No global backward-compatibility claim follows from G01: partial-capture
behavior intentionally changes in Δ1. Keep the three Cargo target directories
isolated; identical package name/version can lead a shared cache to reuse a
binary built in a different source tree (a risk caught during this preflight).
These results are calibration only and do not enter any held-out comparison.
