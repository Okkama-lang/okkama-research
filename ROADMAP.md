# Okkama Research & Evidence · programme roadmap

This is the delivery plan for [epic #1369](https://github.com/Okkama-lang/okkama/issues/1369)
and the [research milestone](https://github.com/Okkama-lang/okkama/milestone/38).
The [payment pilot](methodology/payment-evolution-pilot.md) is the first vertical
slice, **not** the end of the programme. This plan tracks evidence and review
gates, not a calendar promise or a release requirement.

## Stages 0–9

| Phase | Existing work | Exit evidence |
| --- | --- | --- |
| 0. Literature and methods | [#1372](https://github.com/Okkama-lang/okkama/issues/1372), [#1376](https://github.com/Okkama-lang/okkama/issues/1376) | Primary literature map and audit of pinned language/compiler/stdlib, falsifiable H1–H6 claims with mechanism, outcome and disconfirming evidence; record why each selected design is appropriate. |
| 1. Repository and reproduction | [#1374](https://github.com/Okkama-lang/okkama/issues/1374), [#1373](https://github.com/Okkama-lang/okkama/issues/1373) | Reviewed public repository, provenance, immutable source/tooling/environment identifiers and a clean independent reproduction recipe. Describe actual reviewer roles and AI assistance. |
| 2. Errors by Construction | [#1375](https://github.com/Okkama-lang/okkama/issues/1375) | Catalogue with executable ordinary examples and positive controls, static/dynamic/architectural classifications, limitations, comparable mechanisms in other languages and exact diagnostics. Catalogue behavior is not a real-world defect-rate estimate. |
| 3. Comparative implementations | [#1379](https://github.com/Okkama-lang/okkama/issues/1379), [#1377](https://github.com/Okkama-lang/okkama/issues/1377), [#1384](https://github.com/Okkama-lang/okkama/issues/1384), [#1385](https://github.com/Okkama-lang/okkama/issues/1385) | Neutral specifications and independent oracles; idiomatic Okkama, Java, Rust, Scala and Go pilot baselines. Define comparable implementations per question, recurring billing as the flagship replication, and open role/substitution boundaries. |
| 4. Program Evolution Benchmark | [#1370](https://github.com/Okkama-lang/okkama/issues/1370), [#1381](https://github.com/Okkama-lang/okkama/issues/1381), [#1380](https://github.com/Okkama-lang/okkama/issues/1380) | After freeze, run equivalent baseline and requirement changes, private representation refactoring and policy substitution; preserve exact artifacts, tests, module/API effects, defects, counterexamples and parity. |
| 5. Runtime and architectural cost | [#1371](https://github.com/Okkama-lang/okkama/issues/1371), [#1388](https://github.com/Okkama-lang/okkama/issues/1388) | Verified equal work on micro and realistic scenarios, per-backend/mode, with startup, allocations/memory/GC and throughput or tail behavior as applicable. Report raw observations and uncertainty, not a speed ranking. |
| 6. Formal analysis | [#1386](https://github.com/Okkama-lang/okkama/issues/1386) | Explicit operational models and assumptions for successors, roles, caps, equality and effects; distinguish local theorem, conjecture and implementation correspondence, report counterexamples. |
| 7. Independent developer evaluation | [#1387](https://github.com/Okkama-lang/okkama/issues/1387) | Reviewed, ethically authorized study protocol and results addressing comprehension/reasoning and selected defects. No human claim without measurements; report sample, uncertainty, negative results, familiarity, randomization/counterbalancing and AI-use policy. |
| 8. Public technical reports | [#1378](https://github.com/Okkama-lang/okkama/issues/1378), [#1373](https://github.com/Okkama-lang/okkama/issues/1373), [#1389](https://github.com/Okkama-lang/okkama/issues/1389) | First full payment-pilot report, then separate replication/track reports and a synthesis. Include claim–evidence links, checked reproduction, exclusions and limitations; pilot publication does not close the programme. |
| 9. Website and publications | [#1389](https://github.com/Okkama-lang/okkama/issues/1389) | Research & Evidence index linking reproducible findings and proof artefacts. Mark hypotheses and unresolved points distinctly; no unsupported comparative rankings or generalizations. |

## Coverage across neutral case studies

Begin with one completed payment-ledger vertical slice before extending the
matrix. Recurring billing is the flagship follow-up: lifecycle, proration,
retries, historical prices and composition. Banking exercises numerical
invariants and state preservation; e-commerce exercises evolving rules and
observable contracts; pricing isolates substitutable policies and roles;
reservations exercise expiry and concurrency invariants using a separately
specified serial/concurrent contract. These are distinct replications, not
renamed copies of the pilot. Define primary claims and exact verification per
domain before the scored work.

## Work in parallel without weakening the gates

- Public calibration already exists. The scored pilot still requires baseline
  freeze, matched scaffold controls, a separated task/oracle process, and the
  adaptation freeze. Never backfill scores onto public controls.
- Catalogue entries, formal modelling, neutral billing specifications and
  reporting infrastructure can advance without seeing pilot holdout answers.
- Broader timing and developer studies have separate protocols. Designing a
  developer study does not authorize recruiting participants or obtaining their
  data. An AI-only run cannot stand in for people.
- Publish the reports in [papers/](papers/), with a readable per-report summary,
  executable reproduction and raw non-sensitive artifacts. Provide a Russian
  summary of the synthesis for the owner. Link outcomes back to the research
  issues. Research findings do not block ordinary Okkama releases.

A result can be negative, mixed or inconclusive. An omitted or unperformed stage
cannot be made complete by calling it inconclusive.
