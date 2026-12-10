# Successors and caps under controlled changes

**Primary payment study, December 10, 2026.** This report records six paired
transition-result cases and three paired representation-refactor cases in
Okkama 0.7.4. It compares mechanisms within one synthetic, serial,
in-memory ledger. It is not a ranking of programming languages, a human study,
or a production incidence estimate.

## Short answer

**H2:** Four of six pairs exposed incorrect behavior that both designs
accepted; the remaining two were correctly refused at runtime by both.
None of these held-out cases showed a successor-only static exclusion.
This is compatible with the earlier [public calibration](payment-evolution-pilot.md):
the compiler caught two particular ways of discarding a successor, but the
language does not require that a used result become the current snapshot.

**H3:** One of three planned refactor pairs preserved the frozen API,
clients and observed behavior in both arms. In the other two, unchanged clients
and correct wire observations were not enough: both arms exposed public
declarations that violated the private-representation boundary. Those two
are retained as nonqualifying for strict compatibility, **not as parity**.
No cap or projection advantage was demonstrated in this set.

## What counted as evidence

[F0](../methodology/payment-freeze/primary-f0/f0.json) fixed the original
baseline, exact toolchain and nine slots before task-only instructions were
released. [F1](../methodology/payment-freeze/primary-f1/f1.json) locked the
first submitted patches and a separately approved, symmetric repair before
the evaluator packet was opened. The same cases were then evaluated on
Sparrow JIT and interpreter without pooling the engines as independent
observations. Both engines agreed on the exercised executable paths.
One AI prepared candidate patches without access to the evaluator packet;
separate project AI sessions handled evaluation, scope review and the second
tally. This is internal procedural separation, not an independent human study.

The paired H2 arms used the same callers, domain guard and observations.
The matched H3 arms kept their own typed public contract: a cap and a
deliberately designed immutable projection are not assumed to have the same
nominal types, object identity or retention. The first Okkama implementation
was not rewritten to make the study favorable. There were no timings,
memory measurements, participants or workload scores.

## All nine dispositions

| Slot | Paired outcome | Interpretation |
| --- | --- | --- |
| h2-01 | Both accepted incorrect behavior | Shared counterexample |
| h2-02 | Both accepted incorrect behavior | Shared counterexample |
| h2-03 | Both accepted incorrect behavior | Shared counterexample |
| h2-04 | Both accepted incorrect behavior | Shared counterexample |
| h2-05 | Both correctly rejected the attempted transition at runtime | Parity through domain guards, not static exclusion |
| h2-06 | Both correctly rejected the attempted transition at runtime | Parity through domain guards, not static exclusion |
| h3-01 | Both preserved the frozen API, typed clients and observed behavior | Strict compatibility parity |
| h3-02 | Named clients unchanged and wire results matched; both exposed new module-public declarations | Nonqualifying for strict private-refactor compatibility |
| h3-03 | Both first submissions failed source check; equal lexical remediation restored the wire observations. Both exposed new module-public declarations and changed the representation-taking constructor type. | Nonqualifying for strict compatibility; initial failure and repair are separate |

H2: **6 planned, 6 eligible**, with 4 shared counterexamples, 2 equivalent
correct dynamic refusals, 0 targeted exclusions, 0 earlier-detection cases,
and 0 reverse cases. H3: **3 planned, 1 eligible for strict compatibility**,
with 1 parity and 2 nonqualifying scope/API outcomes. Absence of a qualifying
asymmetry is not proof of equivalence. We found no justified required consumer
edits in the passing strict pair; in the other two, unchanged named clients
do not establish an unchanged wider API.

## Reproduction and limits

The [verification receipt](payment-primary-h2-h3-receipt.md) records the
F0/F1 anchors, separate re-tally, clean replication and full replay. The raw
reproduction bundle is not public. The data are synthetic, but the bundle
would disclose the held-out tasks, evaluator answers, commitment salts and
raw evidence together. Until it is released, outside readers cannot replay
the primary cases from this repository alone. The public calibration
commands and data remain available separately.

A separate internal AI reviewer checked the original raw evidence and
reproduced one H2 slot in a clean directory; all 30 scoped artifacts matched.
The coordinator also replayed 248 primary commands with the pinned full
Linux x86-64 collection and matched the recorded output, diagnostics and
exit statuses byte for byte. Neither replay adds a result to the original tally.

These are purposive cases, not estimates of how often developers make
mistakes. The two unqualified H3 cases are useful evidence about maintaining
module-private boundaries, not evidence for or against cap design versus
projection. Further work could compare the same refactors after enforcing
an explicit private surface in both arms, as a new registered study rather
than a post hoc repair to these results. Read the [calibration report](payment-evolution-pilot.md)
for source size and tooling context; nothing in this study turns line counts
into a measure of cognitive load.

### Коротко по-русски

В шести закрытых парах successor ни разу не дал дополнительного статического
отказа. В четырёх случаях оба варианта приняли неправильное поведение,
в двух оба корректно отказали уже при исполнении. Из трёх рефакторингов
только один сохранил и клиентов, и публичный API в обоих вариантах. В двух
других клиенты и тестовые ответы не поменялись, но наружу просочились новые
объявления, а в одном ещё изменилась сигнатура конструктора. Их нельзя
зачислить как победу или ничью по строгому критерию.
