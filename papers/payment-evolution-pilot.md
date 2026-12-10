# Payment Evolution Pilot: findings from public calibration

**Status: calibration report, not a scored comparative trial.** The original Okkama implementation remains the baseline. It is the first implementation used in this pilot, not an endorsed style exemplar or a sample of how a typical developer writes. We did not rewrite it to make a result look better. This report describes a synthetic, serial, in-memory payment ledger. It does not close the primary study or the [research epic](https://github.com/Okkama-lang/okkama/issues/1369).

## What the cases showed

| Question | Observed result | Limit |
| --- | --- | --- |
| **H2: Does a successor catch a lost update?** | With the same callers and guards, Okkama rejected two specific ways of discarding a successor result: a bare call and the tested `let _` binding. The ordinary immutable action accepted both and left the old snapshot current. | Both arms accepted sending the new value to audit while designating the old value as current. Both rejected invalid transitions through runtime domain guards, not through the type system. |
| **H3: Does a cap protect clients from a change in private storage?** | Replacing stored totals with values derived from the journal required **zero consumer-file edits** both with a cap and with a deliberately narrow immutable projection. All eight Okkama combinations produced byte-identical G01 output. | Parity for this refactor and these immediate readers. The types, materialization, identity and retention behavior need not be equivalent. |
| **Δ3: Can a policy be switched at composition?** | The public controls show equivalent substitution behavior in Okkama, Go, Java, Rust and Scala. In Okkama, only the two eligible, non-replayed amounts 31 and 30 reached the policy on each G03 trace. | The seam had to be built in each implementation. Once it exists, changing the policy is not evidence that one language makes building the seam easier. |

For H2, [the matched case sources and diagnostics](../case-studies/payment/calibration/h2/okkama/README.md) make the boundary visible: the successor insists that the new value is **used**, not that it becomes **current**. Old snapshots being readable as history is valid behavior. Rust's shared-borrow control warns on the bare dropped `Result` by default; treating that lint as an error rejects the bare form, but explicit `let _` still compiles. An ownership-consuming or typestate API was not tested.

For H3, [the cap](../case-studies/payment/calibration/okkama-cap/README.md) and [the projection](../case-studies/payment/calibration/okkama-projection/README.md) each keep their own public contract stable before and after the change. The cap arm returns movements with a typed observation cap; the projection arm returns immutable movement observations. The earlier Linux exercise also recorded a 2,818-response unscored differential trace. We did not rerun that extended trace on macOS. The [five-language refund-policy report](refund-policy.calibration.md) documents the comparison controls separately from any primary claim.

## Code volume and reading effort

The [pinned G01 source inventory](../tooling/payment/domain-count-g01/README.md) initially showed 237 physical domain lines for Okkama and 106 for Java. That is an inventory, not a comparable measure of verbosity: Java can put a guard and its return on one line. The same classified regions contain **1,325 vs 1,284 lexical tokens** (+3.2%) after ignoring whitespace and comments, or **793 vs 705** (+12.5%) with structural separators excluded. Counting all mixed regions as domain changes the differences to +15.5% and +26.0%, respectively. These are two baseline implementations and a sensitivity analysis, not a language ranking or a measure of business-rule count.

A useful example is timeline order: [Scala uses a tuple-key `sortBy`](https://github.com/Okkama-lang/okkama-research/blob/474d2a58cd348802c68ea9aae6c585bd83d43aed/implementations/scala/Ledger.scala#L42); [this Okkama version uses two stable sorts and materializes the result](https://github.com/Okkama-lang/okkama-research/blob/474d2a58cd348802c68ea9aae6c585bd83d43aed/implementations/okkama/ledger.ok#L133-L146). That is a concrete standard-library ergonomics question, not evidence that one grammar is more expressive. No participants were recruited and no cognitive-load, comprehension or performance data were collected for this report.

## Reproduction

The [original G01 checkpoint](../tooling/payment/calibration-checkpoint.md) records 16/16 responses for each of the five implementations. On 2026-12-10 we reran the original Okkama sources from a clean checkout at `e6940eb375eddaa32d48934f996032a30c1916ae` with the installed Okkama/Sparrow 0.7.4 on macOS arm64:

- [G01](../implementations/okkama/README.md): 16/16 in JIT and 16/16 in the interpreter, byte-identical to the recorded Linux output digest.
- [H2](../case-studies/payment/calibration/h2/okkama/README.md): 26 accepted caller/arm cells matched on both engines; the two expected checker rejections reproduced.
- H3: cap and ordinary projection, before and after the published Δ2 patches, each with both engines. All eight cells matched 16/16. The two named consumer files remained byte-identical within each arm.
- [Δ3](../case-studies/payment/policy-delta3/R12.md): all 24 Okkama runner cells matched outputs and their expected trace/no-trace controls across both engines.

The [macOS run receipt](payment-evolution-pilot.macos-calibration.json) records binary and output digests. Use the linked commands for each suite and the archived source and evidence for the earlier controls. The macOS replay was conducted by the project, not by independent external participants. Neither replay is a timing study.

## What remains before a primary conclusion

H2 and H3 each have interpretable calibration results but **no scored primary rows**. The [public eligibility package](../methodology/payment-freeze/README.md) is not a freeze. The [proposed manual lane](../methodology/payment-freeze/operating-protocol.draft.md) requires an exact F0 baseline and separate task/oracle commitments before revealing tasks, then exact F1 changes before revealing evaluator checks. The six H2 and three H3 slots remain unscored. Do not recycle the known examples above as primary cases. Preserve all outcomes, including parity, failed controls and unavailable cases. Record developer workload only in an appropriately approved separate study.

Primary study: [#1381](https://github.com/Okkama-lang/okkama/issues/1381). Full technical report: [#1378](https://github.com/Okkama-lang/okkama/issues/1378). Both remain open.
