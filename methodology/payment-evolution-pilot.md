# Research 01 · Payment Evolution Pilot

**Draft for protocol and oracle review. No compiler cases or scored experiments have been run.** [Research epic](https://github.com/Okkama-lang/okkama/issues/1369).

## Research questions
1. Which particular mistakes in state evolution does a successor prevent that an otherwise matched guarded immutable action does not?
2. With an unchanged public observation contract, does a cap reduce the propagation of edits into clients when storage changes?

Compare idiomatic Okkama, Java, Rust, Scala 3 and Go against the same independent expected traces. Also compare successor vs ordinary immutable action with observation fixed, and cap vs deliberate readonly projection with transitions fixed, within Okkama. Keep typestate a distinct treatment if included. Preserve the respective typed client source before changes; describe materialization and lifetime differences. This is not a population study, a proof of language superiority, or an estimate for a production gateway.

## One synthetic contract
Deterministic serial in-memory ledger, no database, network, real customer data, implicit time or concurrency. JSONL: one response per input, in input order, correlated by unique step ID. IDs and idempotency keys are nonempty lowercase ASCII alphanumeric, hyphen or underscore. Timestamps are supplied integers in [0, 10^9], affect display ordering only. Money is integer minor units in one currency. Envelope accepts signed integers in [-10^9, 10^9]; write amounts must be positive. The harness checks shape and domain-independent ranges before invoking candidates.

Baseline write operations: authorize(payment,key,amount,at,approved), capture(payment,key,amount,at), and expire(payment,key,at). Authorization succeeds as a command whether approved (state authorized with requested amount) or declined (state declined, authorized total zero); the supplied decision is not a gateway. Capture is permitted from authorized and requires the full amount; expiry is allowed only while authorized and uncaptured, preserving the historical authorized amount. Every accepted fresh command posts exactly one event. Errors do not post or change a payment. Reads: summary by payment exposes payment, state, authorized, captured, refunded; timeline exposes key, kind, at, amount; summaries exposes membership by payment. Expiry amount is zero; decline event records requested amount. Unknown reads return unknown_payment. Command responses expose payment and result kind; capture/refund also report applied amount.

Writes: first check idempotency by (payment,key), using typed payload/kind including timestamp, excluding step ID. Exact replay returns the original outcome (even domain failures) without posting or invoking policy; mismatched payload returns key_conflict without overwriting prior results. For a fresh key, precedence: already_exists for a duplicate authorization, or unknown_payment for other writes to a missing payment; then invalid_state, invalid_amount, exceeds_remaining, partial_not_supported (baseline only), and policy_denied (refund only). Record fresh domain failures for subsequent retries. A rejection does not change the ledger, though its idempotency outcome is recorded.

| Change | New behavior | What stays fixed |
| --- | --- | --- |
| Δ1: partial operations | Partial captures from authorized or partially_captured; final capture transitions to captured. Refunds after full capture and while partially_refunded, up to captured minus refunded; track partially_refunded/refunded. Expiry still only before any capture. | Existing successes and unaffected errors; explicitly register the historical partial_not_supported fixture as expected to change. |
| Δ2: internal representation | On the original baseline, derive totals from internal movements rather than stored totals. Private indexes, status and idempotency structures may remain. | Exact public contract, old oracle, unchanged source of the summary and timeline clients. Count composition changes separately. |
| Δ3: policy substitution | On Δ1, add PerRefundLimit alongside default AllowEligible. Limit 30 applies after eligibility and amount checks; 30 allowed, 31 denied. | Old behavior under default configuration; select policy only at composition boundary. Test that an exact retry does not call policy twice. |

### Independent oracle and self-controls
A separate state table and hand-derived golden traces must agree. Bounded ordinary sequences exercise statuses, retry, money and the invariant 0 ≤ refunded ≤ captured ≤ authorized. Each accepted fresh command posts once; retries and failures do not. Keep raw input and output alongside parsed comparisons:
- Stream order is contractual. Timeline is ordered by (at, key), key compared in ASCII order; include tied and out-of-order timestamps in golden traces. Wrong ordering fails.
- Summaries are an unordered set by payment. Reordering passes. Duplicate, missing or additional IDs and changed totals fail. JSON object property order and whitespace are not contractual; reject duplicate fields.
- Self-test the oracle against ordinary wrong outcomes: changed error precedence, missing movement, double posting on retry, wrong aggregate, invalid state. A legitimate permutation of unordered output must still pass.

## Endpoints
**H2:** preregister paired typed-source cases for discarded transition result, unavailable transition, stale immutable value reuse and state preservation after rejection. Keep compiler checks separate from ingress, which must return the specified dynamic outcome. Report static exclusion for the intended reason, dynamic rejection before write, accepted/correct, accepted/incorrect, or invalid/unmeasured. Include a compiling control for each negative. Support added prevention only when a matched incorrect acceptance or dynamic rejection moves to justified static exclusion and the valid control remains accepted. Count converse cases, and distinguish linter findings from compiler guarantees.

**H3:** record semantic edits to predeclared consumer modules, exact API deltas, and the unchanged-source build plus old oracle result. Support differential benefit only if the cap arm preserves behavior and clients while the matched ordinary projection actually requires client edits. Zero vs zero is parity. Failed builds are not zero edits. Keeping names/types with altered values or promised ordering fails equivalence.

Secondary: module/API/dependency/test changes, non-generated diff and separately recorded human vs AI-assisted effort. Do not infer maintainability from LOC. Runtime is conditional on equal work and successful oracles: monotonic timing, separate warm/cold processes and Sparrow modes, balanced same-host blocks, raw observations and output hashes. Freeze hardware/toolchain/flags, planned sample count, meaningful effect band and exclusions after unscored calibration but before the primary run. Publish invalid, negative and inconclusive results and reasons.

## Gates and reproducibility
Before any scored run, review and freeze protocol, hypotheses, oracle, untouched score fixtures, toolchain manifest, analysis and baseline idioms in a public commit. Record amendments and label post-hoc analyses exploratory. Supply verify/run/report, allow rebuilding tables from raw observations, and seek an independent clean reproduction. Do not claim compiler tests are proofs. Separate defects from research outputs. Use pinned [Okkama v0.7.4 documentation](https://github.com/Okkama-lang/okkama/blob/v0.7.4/docs/agents/language.md) as the audit baseline, or document a justified version change.

Sources: [SIGPLAN evaluation](https://sigplan-pages.sigplan.hosting.acm.org/Resources/EmpiricalEvaluation/), [SIGSOFT empirical standards](https://www2.sigsoft.org/EmpiricalStandards/), [Parnas on information hiding](https://doi.org/10.1145/361598.361623), [Kalibera and Jones on benchmarking](https://kar.kent.ac.uk/33611/).
