# Okkama research: evidence checkpoint

This is a dated account of public calibration, not the outcome of the primary experiment. The question is where language design helps maintain an evolving program, not which implementation wins a timing contest.

| Question | What the public evidence says | What it does not say |
| --- | --- | --- |
| Do successors catch a missed state change? | In the matched Okkama calibration, the compiler rejected specified forms of discarding the transition result. An explicit stale-snapshot selection remained possible. | A rejected expression is not proof that successors enforce freshness or prevent every missed transition. |
| Does a cap protect clients against changes to private storage? | Both the cap and an ordinary typed projection preserved the existing clients and observations in the stored-totals-to-event-derived calibration. | This case did not distinguish the designs. Neither result guarantees representation independence for arbitrary clients or refactors. |
| Can a policy change be isolated? | Okkama, Go, Java, Rust and Scala preserved the shared controls when refund policy was substituted. | That does not rank the designs or show how independent developers would compose them. |
| Is recurring billing ready for comparisons? | Java, both Okkama engines, and the independent Python oracle agreed on 44 new typed receipts in B3. The implementation checks also retained 99 older receipts. | Matching outputs does not establish that a design was easier to modify. |
| Is the runtime comparison ready? | The same W1 workload produced matching untimed correctness receipts: 483 commands and 96 posts. | These are not timing measurements, a memory comparison, or a language ranking. |

## Reproduce and inspect

- [Payment calibration and source controls](https://github.com/Okkama-lang/okkama-research/blob/1a0aedb68a9984887ee8eda0eab191e23eadeee8/methodology/payment-freeze/README.md)
- [Refund policy calibration](https://github.com/Okkama-lang/okkama-research/blob/001ce700ccefb2538a2519dbfceedabf769b679b/papers/refund-policy.calibration.md)
- [Recurring billing B3 inputs, code and receipts](https://github.com/Okkama-lang/okkama-research/blob/8c97978ac71e6219d538dd8dc10c15743716e1f6/papers/recurring-billing-b3.calibration.md)
- [W1 correctness-only tooling](https://github.com/Okkama-lang/okkama-research/tree/c4d08e611a0b7b2de6f308cb0a56ffca5970bf2d/tooling/runtime-w1/completion)

The payment pilot will report all nine planned slots, including any unmeasured cases and their reasons. Neither the exact pre-experiment review and freeze nor the primary runs are complete. Independent developer studies, broader replication, and runtime measurements are distinct tracks. No developer data or human-comprehension result is reported here.
