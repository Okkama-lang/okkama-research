# Okkama Research & Evidence: first programme report

[Russian synthesis](research-synthesis.ru.md) ·
[Evidence standards](../methodology/closeout-evidence-audit.md)

We tested where explicit state transitions, views, and roles help, and
where a well-designed conventional abstraction does just as well. The
results do not rank languages or estimate human experience.

| Claim | What was established in scope | Remaining question |
|---|---|---|
| H1 · Semantic safety | [Executable exclusions](../semantic-safety/), including [alias and collection controls](../semantic-safety/aliasing/), show exactly what concrete programs the baseline rejects and what snapshots retain. | Independent developer defect incidence; generalized guarantees for external mutable resources. |
| H2 · Successors | In the [registered payment cases](payment-primary-h2-h3.md), both arms accepted four wrong outcomes and both correctly refused two. No successor-only static exclusion in those six. The [local model](../formal/successor-use-vs-currentness.md) separates using a result from making it current. | Wider sampled application protocols, not a universal lifecycle guarantee. |
| H3 · Caps | One eligible parity case in the original trial. Two original cases failed the API gate. Two [new public strict refactors](https://github.com/Okkama-lang/okkama-research/blob/c81d3665256fd06c2a98e8c5338877d7bc1215b0/case-studies/payment/h3-refactor-followup/README.md) maintained the entire pinned surface and the unchanged consumer in both arms. | New observers (equality, identity, retention, effects) need new obligations. |
| H4 · Role substitution | [Five implementations](refund-policy.calibration.md) isolated a refund policy change. In a [separate provider comparison](../case-studies/role-provider-substitution/), Okkama and Java both rejected missing nominal implementation, and both accepted a well-typed but behaviorally wrong provider. Common tests detected it. | Binary compatibility and organizational effects were not tested. |
| H5 · Comprehension and maintenance | [B4 recurring billing](https://github.com/Okkama-lang/okkama-research/blob/c7b0457c36d3e6f56a0efbe4b49e66106d29280d/case-studies/recurring-billing/b4-results.md) compared real changes and equivalent behavior in four languages. That is structural evidence only. | The [human-study plan](../methodology/human-study/protocol.md) was not executed; no recruitment or measurement. |
| H6 · Runtime cost | [Equal-work correctness](../tooling/runtime-w1/completion/) established a functional preflight; [protocol](../methodology/runtime-payment-protocol.md) separates startup from warmed measurements. | No new comparative time, memory, or GC experiment in this report. |

The [serial reservation replication](../case-studies/serial-reservation/)
matched 4,000 typed responses in Java and Okkama with a neutral oracle.
Shared negative controls distinguished adjacency and preservation of a
booking when a move fails. This supports equivalence for the tested
serial rules, not concurrent reservations or unrelated applications.

The [effect counterexample](../formal/effects-rollback/) distinguishes
nonpublication of a successor from rollback of an external effect. The
[ADT comparison study](../formal/adt-equality/) separates a local lemma
for the #1348 design from observed behavior of the v0.7.4 compiler.
Neither is a proof of full language soundness. The older
[finite-client proof](../formal/finite-client-trace-independence.md)
states exactly which observations a representation relation must preserve.

Some results are parity, some are counterexamples and some are unmeasured.
The original held-out archive is not public; the primary report exposes
registration links and a replay receipt, not all private data. The new
cases carry independent public reproduction instructions without disclosing
the original held-out material. AI-authored implementations are identified
and their tests can be rerun; those facts are not a human study.

## Programme ledger

- **Delivered:** public methodology and claim register; common payment
  specification and oracle; five pilot baselines; catalogue controls;
  payment and billing evolution experiments; strict cap follow-ups;
  policy substitution; serial reservation replication; bounded models
  with explicit scope; public report and replay instructions.
- **Scoped limitations:** not every application/domain in the research agenda
  was implemented; not all syntax interactions or the entire formal
  semantics were proved. The originally held-out study has no public full
  archive. The public replacements are exploratory, not relabeled primary.
- **Not executed:** participant studies, runtime cost measurement and external
  replication. These remain work for a later phase with participant access,
  an approved protocol or separate measurement authorization. They are not
  counted as completed or as null results.

No research result here changes a release gate or claims a new implemented
language feature. Findings about convenience methods can inform separate
stdlib work; polish is not evidence for a language guarantee.
