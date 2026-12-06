# Payment pilot: public eligibility package

This is evidence for choosing and freezing candidates, **not an approved F0** and not a primary experiment result. It contains no hidden tasks, answers, or salts. The [operating protocol](operating-protocol.draft.md) is the proposed manual, reviewed execution lane; the runner and checksums here verify public controls, not authorization or scoring.

| Control | What it establishes | What it does not establish |
| --- | --- | --- |
| [Original H2 full-only matched arms](../../case-studies/payment/h2-original/) | S and A both pass 16 arm × engine × scenario cells; 16 G01 wire rows, 10 directed full-only rows, and two typed controls in each arm/engine combination as applicable. | That the old and new implementations are interchangeable. Δ1 deliberately fails the full-only expectation at p02 in both engines. |
| [Δ1 typed raw receipts](delta1-typed-public-receipts/) | S and A produce the same exact typed outputs on smoke, evolution, and visible/muted observation controls, 16 cells on the two Sparrow engines. | Behavior of any unseen request, upstream events before dispatch, or internal identity equivalence. |
| [H3 pre-change baseline](../../case-studies/payment/h3-baseline/) | Both stored-total candidates satisfy public G01 with their fixed, typed clients. | That their actual private refactors will be compatible or that cap and projection public types are identical. |

## Section to verify before sign-off

- Admit only the original full-only and Δ1 source/control sets listed above for H2; the fixed treatment is consumption of a successor versus publication of a fresh immutable value. An equivalent caller-site substitution must be possible in both arms. Reject unmatched setups as unmeasured, not as evidence.
- Admit only the two stored-total H3 candidates above. The only initially writable H3 paths are each arm's `ledger.ok`, limited to private representation and the code adapting it. Main, wire, summary, membership and timeline clients remain byte-for-byte; any authorized remediation is recorded distinctly.
- Use complete official Okkama/Sparrow 0.7.4 Linux x86-64 archive, not a local worktree build. Check source, executable, standard-library and experiment-file hashes; record exact installed host identity where available and actual tool/host constraints. No timing endpoint.
- Pair every candidate with its frozen original positive control. A known calibration run may never stand in for the independently committed primary case, even if it checks the same mechanism. Results from interpreters are recorded separately rather than pooled.
- Lock strict normalization, semantic diagnostic reason codes, exactly which observation is admissible at each boundary, retry policy and equal remediation before releasing any primary task. A targeted rejection versus an ordinary dynamic refusal is earlier detection, not prevention of an otherwise accepted defect.

## Review and release

Before the first task is opened, F0 still needs an exact byte inventory on a public anchor; the documented lock and independent scoped review attestation for the proposed lane; and signed-off role, commitment and release-order receipts as specified in the runbook. Before the oracle is used, each scoped candidate attempt must have its own F1 lock and reviewer clearance. These checkpoints are deliberately separate. Public test output and checksums are not substitutions for either one.
