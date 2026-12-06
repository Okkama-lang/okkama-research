# Payment Evolution Pilot · preregistration candidate

**Status: draft for review. Not frozen; no primary experiments started.** This
document specifies what would qualify as a scored result. The public
[G01–G03 controls](../case-studies/payment/fixtures/), [evolution calibration](../case-studies/payment/calibration/)
and [typed H2 calibration](../case-studies/payment/calibration/h2/) are excluded
from primary evaluation. Renames, amount changes or trivial restatements of
those cases are also excluded. The [language-neutral contract](payment-evolution-pilot.md)
defines the domain; this document defines the inference and freeze rules.

## Questions, units and decision rules

| Track | Primary contrast | Unit and recorded outcome | What counts as evidence in either direction |
| --- | --- | --- | --- |
| H2: transition-result use | Same Okkama Payment client and guards; successor (S) vs guarded ordinary immutable action (A) | One paired source-level mutation, with matching compiling positive controls; classify mechanism and observable behavior | S-only targeted semantic exclusion and A accepting wrong behavior supports prevention **for that pair**. A-only exclusion counts against S. Both exclude for the intended reason or behave equivalently: parity. Misuse accepted by both stays a counterexample. |
| H3: observation stability | Same Okkama transition logic with cap vs deliberately designed immutable projection | One private representation change, exact public observation contract, one predeclared consumer set | One arm has compatibility only if unchanged typed consumers build and original observable semantics pass. A benefit requires the comparator to need a justified semantic consumer/API change to regain compatibility. Zero/zero means parity; failure or unresolved remediation is not zero edits. |

H2 comprises **six pairs**, two distinct motifs per family: lost result, wrong
current value despite result use, and rejected transition. Include valid
reads of old snapshots in controls. In each pair use one intentional source
change, the same observation where possible, and a predefined diagnostic
category/location, not exact phrasing. Classify independently:
targeted static exclusion, wrong-reason/setup failure, configured lint denial,
accepted with warning, rejected dynamically without a new transition,
accepted/correct, accepted/incorrect, or invalid/unmeasured. Preserve warnings
as separate evidence and mark a pair unmeasured if a positive control fails.
The snapshot count does not establish behavior of external storage. Rust
default and deny-lint are contextual arms; an ownership-consuming typestate
comparison, if added, is exploratory with its own API tradeoffs.

H3 comprises **three storage-only changes**. Lock typed consumer bytes,
required access, exact signatures, query meanings, ordering and lifetime
assumptions before any change, and test the previous observations against both
refactors. Keep requirements/API changes (partial operations or new policy)
outside this H3 endpoint. Recipe/setup edits may differ by arm, but complete
them before freezing and report them separately. Review non-propagating fixes
on both sides under the same constraints. An ordinary projection shown to
work without consumer edits defeats a claim that those edits were necessary.
Report required semantic changes to consumer modules, public API and
composition separately; formatting and line counts are descriptive only.

Use five idiomatic language implementations as context, not as causal proof of
an Okkama feature. The matched Okkama pairs are the primary contrast, not a
contest between languages. Record benign behavior, contrary results and
unmeasured rows alongside supporting results. Report each case and the number
of eligible pairs in each category, not p-values or a combined winner score.
These cases are deliberately selected; they do not estimate population
frequencies, developer comprehension or maintainability.

## Ordering and independence

1. **Design.** Candidate authors may see this protocol and the public
   calibration. A separate evaluation author, without candidate code or
   calibration results, prepares **two** packets: task instructions and
   evaluator-only expected observations/reason rubric. A separate reviewer
   checks independence from the public controls, equal eligibility and the
   correctness of the oracle. Identify actual affiliations and AI involvement
   in the record. Separation of AI workstreams is not external human review.
2. **F0: baseline freeze.** Publish a manifest with the immutable protocol,
   candidate source revisions, toolchain/build/runtime identities, exact
   commands and environment, locked consumer files, acceptance oracle
   interface, analysis code and commitments for **both** evaluator packets.
   Canonical bundle bytes: UTF-8 strict JSON with sorted keys, compact
   separators, LF terminator, no duplicate keys, NaN or Infinity. Each
   packet has a separately generated 32-byte random nonce. A commitment is
   hex SHA-256 of raw nonce bytes followed by exact bundle bytes. Record
   counts, allowed changes, mechanism families and exclusions publicly.
   Publish F0 before opening the task packet. A template, digest alone, or
   passing checker is not a preregistration.
3. **F1: adaptation freeze.** Release task instructions only. For H2 the
   evaluator applies the specified paired caller changes to frozen arms.
   For H3 allow untimed adaptation on disposable copies of F0. Keep the
   same admissible scope and opportunity to submit a fix for both arms.
   Freeze exact caller/representation patches, owners and deviations at F1
   before opening evaluator-only checks, answers or reason rubric. Do not
   collect a primary developer time metric. Execute exact frozen commands
   and keep the first outcomes. In the fixed-slot operational lane, once
   formally adopted and bound at F0, there are exactly nine planned slots
   (six H2, three H3); this supersedes the earlier reserve option. No reserves,
   substitutions, or dropped slots: retain each disposition and its reason,
   including unmeasured cases. An unchanged and documented rerun, at most
   once for diagnosed infrastructure failure, repeats the same slot and
   retains both attempts; it is not a substitution.
4. **Review and disclose.** Assign the reason classification while blind to
   the desired result where possible; language and compiler are inherently
   visible, so document the limits. Review paired diffs and reproduce outside
   the original build directory. Disclose the two packet bundles and nonces,
   exact initial outputs, review decisions, patch history and exclusions in
   the report. If author access leaked or a task was already seen, move that
   case to calibration. If a change follows exposure to results, preserve the
   original classified attempt and label the amendment/exploratory rerun.
   Never substitute a different backend, rewrite an oracle after the fact, or
   silently discard a failing pair.

## Publication gates

**Public calibration:** done for the first synthetic payment case.
**Protocol:** this draft; reject a run until a checked frozen manifest exists,
held-out separation is documented and eligible positive controls are locked.
**Report:** see [deliverables and acceptance checks](../papers/README.md).
The report must distinguish measured semantics from design intent. A human
developer study, a recurring-billing replication and runtime cost measurements
are separate tracks; their absence must be explicit, not disguised as evidence.

Method references: [ACM SIGPLAN empirical evaluation guidelines](https://sigplan-pages.sigplan.hosting.acm.org/Resources/EmpiricalEvaluation/)
and [ACM SIGSOFT empirical standards](https://www2.sigsoft.org/EmpiricalStandards/).

Use the [manifest verifier and example](../tooling/prereg/README.md) to check
byte-level consistency. This does not certify reviewers or custody.
