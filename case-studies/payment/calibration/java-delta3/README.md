# Java 21 Δ1 and Δ3 · immutable records, a selectable policy

Unscored public development calibration. Starts from the [Java G01
adapter](https://github.com/Okkama-lang/okkama-research/tree/06b8b34a7d510675f64c4c9eac856d78af0ad66d/implementations/java).
The ordinary Java treatment uses immutable domain records and a
single-method policy interface, not Okkama-specific syntax or behavior.
The two snapshots are in distinct source sets; do not compile them together.

- `delta1/`: evolve the domain records to retain capture/refund totals and
  partial states, add an explicit refund command/outcome, and retain the
  original replay index, ordering and JSONL dispatch shape. Fresh writes
  calculate a transition and replace the old immutable payment value only
  on success. A capture event records `captured` and a refund event
  `refunded` even while the aggregate is partial.
- `src/`: the Δ3 setup adds a `RefundPolicy` functional interface and a
  guarded invocation. Composition supplies a policy once at process start.
  Allow-eligible is the default; the alternative rejects individual
  eligible amounts above 30, not the cumulative refund total. The
  ledger performs existence/state/amount/remaining guards and idempotency
  before policy, and a policy denial has no transition or event. The
  chosen implementations are pure functions of amount; the Java interface
  alone does not impose effect freedom. There are no timings, ranking, or
  claims about real payments/data infrastructure.
- **Substitution**: compare the same Δ3 executable invoked with different
  CLI arguments. No source edits to the engine, callers, serialization,
  interface or policy are needed at substitution time. The one-time Δ3
  setup relative to Δ1 did change the engine and composition. Neither
  statement implies that introducing a different domain contract must
  be a composition-only edit.

## Reproduce

From repository root, copy this package to
`case-studies/payment/calibration/java-delta3/`. Use the exact OpenJDK
Linux x86-64 build `21.0.13.1+2-1-deb13u1-Debian`, Git, SHA-256 tooling
and Python 3. Obtain the four JARs specified in
[`dependencies.sha256`](dependencies.sha256) from their ordinary Maven
Central distribution or the existing public Java build's verified cache.
The verifier invokes ECJ 3.39.0 with `--release 21 -proc:none`; Jackson
2.18.3 is the fixed JSON codec. It checks hashes of the resolved Java
binary and module image, the four JARs, and both source blobs in the
original Java G01 parent. It requires a pinned environment rather than
silently switching to javac or a different JVM distribution. No network
access is needed to verify once tools/dependencies are present.

```sh
sh case-studies/payment/calibration/java-delta3/verify.sh /absolute/path/to/verified-jars
```

The test-only spy sees `[31, 30]` under default, explicit allow and
limit selection. Unknown payment, invalid state, invalid amount, excessive
amount, exact success/error replays and key conflict never call the
policy. The run additionally rejects an invalid policy argument before
accepting any JSONL input (exit 2, empty stdout). Public comparator results:

| Control | Observed |
| --- | --- |
| G01 pinned baseline, Δ1 and Δ3 defaults | 16/16 each, byte-identical stdout SHA-256 `d0c992f567476255749c82b23914ffc51b976c54c681210f1850aff490f142c2`. |
| G02 Δ1 vs Δ3 default and explicit allow | 15/15 each, byte-identical stdout SHA-256 `16cbb49295f22e1baf40e8133a55120bbf3e2ca152fd8108754f8757b634a260`. |
| G03 allow and 30-unit limit | 11/11 each on identical input SHA-256 `2125fb487e5857ce43090440e9310d726550f965218db8ea7d4f030b4f18c13a`. Allow output SHA-256 `73dbb00b9de22893e4927dd715a69407de91ee6d503baed2b74dccdb26c6e21a`, refunded 61. Limit output SHA-256 `04c4a45ecd1b9860a1098b33e6aebca43ce9efccf17dae1a01ab1010557ca41c`, refunded 30. |

G01 parity is bounded to that published control: it does not claim that
partial captures retain their baseline behavior outside G01. Every supplied
case above is calibration, not held-out or primary scored evidence.
