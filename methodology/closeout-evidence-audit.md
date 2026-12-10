# Evidence review for the research closeout

Targeted methods review, not a systematic survey. The
[SIGPLAN Empirical Evaluation Guidelines](https://sigplan-pages.sigplan.hosting.acm.org/Resources/EmpiricalEvaluation/)
inform the questions, artifact and validity checks. The
[ACM SIGSOFT empirical standards](https://www2.sigsoft.org/EmpiricalStandards/docs/standards)
motivate separate rules for case studies, developer experiments and benchmarks.
[Kaijanaho’s dissertation](https://jyu.finna.fi/Record/jykdok.1504135)
is a methodological rationale for evaluating design decisions, not evidence
for Okkama. For any future measured runtime study,
[Kalibera and Jones](https://kar.kent.ac.uk/33611/) informs repeated, nested
trials and reporting uncertainty.

| Evidence | Supports | Does not support |
|---|---|---|
| Released compiler, intended diagnostic, matched positive control | Scoped static exclusion or syntax restriction | Frequency of defects or other versions' behavior |
| Neutral oracle and admitted candidates | Observed behavior on the shared cases, including parity, counterexamples, or regression | Equivalence on arbitrary programs; human or performance results |
| Registered within-project packets with digest locks | Eligibility and results under the registered design | External independence; public replay while inputs remain sealed |
| Proof in a small model | A theorem with explicit premises | Compiler soundness without correspondence proof |
| Structural change and lexical counts | Description of pinned candidate edits | Comprehension, effort or maintainability as a population outcome |
| Equal-work correctness preflight | Functional calibration | A measurement of speed, memory, or backend cost |

Synthetic serial domains exclude production failure modes and concurrency.
Project AI authors/reviewers are not independent developers; explicit
separation is not external review. An observed effect, lifetime or equality
operation can distinguish implementations with identical public receipts.
Record content and method provenance; do not pool engine reruns, realign
outcomes post hoc, or disguise nonqualifying data as negative evidence.
