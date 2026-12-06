# What an immutable transition does—and does not—guarantee

**Payment Evolution Pilot · evidence-backed draft.** Used public calibration,
not a preregistered comparative trial. No primary cases are reported here.
The evidence concerns one synthetic, serial, in-memory ledger and named
clients, not production payments. This draft does not complete the
[technical-report ticket #1378](https://github.com/Okkama-lang/okkama/issues/1378)
or the broader research programme.

The strongest result so far is narrow: **an Okkama successor can reject
an accidentally unused replacement value; it cannot force the program to
designate that value as current.** Neither a cap nor an ordinary immutable
projection needed client edits in the tested storage refactor. Refund-policy
substitution was feasible through an Okkama role, a Go function value and a
Java functional interface in public calibration. None of these observations ranks the languages.

## 1. One contract, five baseline implementations

Under [the language-neutral contract][contract], commands authorize, capture
or otherwise update a payment, with matching retries returning recorded
outcomes. Queries expose summary, timeline or membership. The common oracle
checks ordered timeline entries, expected failures and unchanged observation
semantics rather than requiring identical JSON encoders. Unordered summary
membership and JSON property order may vary.

The [G01 checkpoint][g01] reports **16/16 matched responses, exit 0** for each
of Okkama v0.7.4 (Sparrow JIT and interpreter), Go 1.25.0, Java 21 (ECJ 3.39.0
targeting 21 and OpenJDK runtime 21.0.13.1), Scala 3.3.7 and Rust 1.89.0 on
Linux x86-64. Okkama's two engines produced byte-identical output. This
calibrates adapters on one trace, not all inputs; `javac` was not tested.

## 2. H2: using the result is not publishing it

The [paired Okkama calibration and Rust control][h2] keeps the Okkama caller,
guard and observer fixed while varying the transition implementation:
successor (S) or ordinary action constructing a fresh immutable value (A).
The separate Rust comparison uses a shared-borrow receiver and a returned
`Result`; it does not test an owning typestate API.

| Caller behavior | Okkama S | Okkama A | Rust control |
| --- | --- | --- | --- |
| Drop the result with a bare call | Semantic error | Accepts; old value remains current | Default warns and accepts; configured `-D unused-must-use` rejects |
| Ignore it with the tested binding named `_` | Semantic error in this case | Accepts; old value remains current | Explicit `let _` accepts even under deny |
| Audit the new value and designate the old value as current | Accepts wrong designation | Same | Same |
| Designate the new value as current and inspect the old value as history | Accepts correct observations | Same | Same |
| Attempt a forbidden state transition and observe its outcome | Domain guard rejects dynamically | Same | Same |

There were 28 Okkama caller × arm cells (26 accepted with matching observations
on both engines; two intended checker rejections). The Rust control had
28 caller × lint-policy configurations, 27 executed traces and one targeted
lint denial. A lint promoted to an error is a build policy, not the same
mechanism as a language semantic rejection. Old snapshots are useful and valid
as history. An audit can consume the result without publishing it, as shown
by both the executable example and the [small abstract counterexample][formal].
The observation called “current” here is synthetic; it does not measure storage,
external effects or rollback.

## 3. H3: unchanged clients in one representation change

In [public Δ2 calibration][evolution], the private payment representation
moves from stored totals to calculated totals derived from recorded movements.
The two Okkama arms keep the same transition logic. One exposes a cap; the
other deliberately materializes narrow immutable observations, not a straw-man
set of field getters. Both rebuild their declared typed consumers unchanged
and match G01 before and after the change on both Sparrow engines: all eight
outputs are byte-identical. This is **parity for this case**, not evidence that
storage changes are free or that all clients and lifetimes are compatible.
Java, Scala, Rust and Go also preserve each arm's declared clients and G01
output in the corresponding public Δ2 exercise.

The later [stored-totals baseline][h3baseline] separates summary, timeline
and membership consumers, records their checksums, and reruns the original
G01 before any scored refactor. It is an F0 candidate, not an F0 seal
or an experiment result. Differences in materialization, object identity,
ownership, and retention are not decided by wire parity.

## 4. Δ3: composition matters more than a language ranking

[Okkama's role-based policy seam][r12] chooses the default allow-eligible
policy or a 30-unit per-refund limit at composition; the client, ledger and
wire sources do not change between selections. State, positive amount and
remaining-balance checks run before policy. The ledger looks up known requests
before dispatch, and caches typed refusals as well as successes. Tracing
recorded only `[31, 30]` on both G03 fixtures and `[100]` on G02, not extra
calls on invalid inputs or replays. Across two arms, two engines, three
scenario/policy pairings and traced/untraced variants, all 24 cells matched
(G02: 15/15; each G03: 11/11). Production and traced outputs agree within each
policy; the limit correctly rejects 31 and accepts 30.

The published [Go control][go-r12] uses a function-valued policy and the
[Java control][java-r12] uses a functional interface, both selected at the CLI
composition boundary. Each matches both G03 fixtures 11/11 on identical input
and its G02 parent 15/15 with unchanged stdout under the allow policy. Both
spies see exactly the two eligible amounts, 31 and 30, once each. Establishing
the seam required setup in all three designs; changing the policy after that
is not the same cost as establishing the seam. This is equivalent behavior
and composition for these controls, not a language-specific advantage.

## 5. What still makes this a draft

- **Primary design and runs:** complete and publish the exact [F0/F1 protocol
  and locks][prereg] before the respective reveals. F0 pins baseline code,
  consumers, toolchains and rules; F1 pins submitted adaptations before
  checking sealed expected observations. Validate controls and dispositions
  first. No public calibration row is eligible for primary credit.
- **All G03 baselines:** independently reproduce Okkama, Go and Java; complete
  or explicitly classify the Scala and Rust controls, with genuine
  substitution, guard ordering and replay evidence. Do not mix the separate
  billing case study into this pilot's results.
- **Runtime (H6):** separate matched-work, pinned-host protocol with raw
  timings, memory, allocation and startup evidence. This draft contains
  **no timings or memory results**, and a passing trace is not a speed claim.
- **Independent reproduction and people:** rerun the released materials away
  from the original build directory and record exact output and limitations.
  No human comprehension, defect-rate, learning-effort, or maintainability
  data were collected here. Those need an appropriate [separate study][human];
  separated AI roles are not independent human review.

### Primary result table (reserved, no entries)

| Eligible paired case | Controls and eligibility | Outcome per arm and mechanism | Required consumer/API edits | Evidence / exclusions |
| --- | --- | --- | --- | --- |

When completing this table, record failures and unmeasured cases as well as
parity and advantages. A failed control gives no prevention credit; a failed
build is not zero edits. Do not generalize from a small purposive sample.

[contract]: https://github.com/Okkama-lang/okkama-research/blob/7e370a4168eef8ae38aeaf081697ae90454c1fc7/methodology/payment-evolution-pilot.md
[g01]: https://github.com/Okkama-lang/okkama-research/blob/55813e737e992e68163090d704435d005e76c789/tooling/payment/calibration-checkpoint.md
[h2]: https://github.com/Okkama-lang/okkama-research/tree/06b8b34a7d510675f64c4c9eac856d78af0ad66d/case-studies/payment/calibration/h2
[formal]: https://github.com/Okkama-lang/okkama-research/blob/249b9134ee949da6df91c2418c4530e0d70e53aa/formal/successor-use-vs-currentness.md
[evolution]: https://github.com/Okkama-lang/okkama-research/tree/f4e632e081b6c469f760f8b10b06779cca9e6918/case-studies/payment/calibration
[h3baseline]: https://github.com/Okkama-lang/okkama-research/tree/34ec59372bd73ca0efed04d3fbe66b640bf0d3c4/case-studies/payment/h3-baseline
[r12]: https://github.com/Okkama-lang/okkama-research/blob/34ec59372bd73ca0efed04d3fbe66b640bf0d3c4/case-studies/payment/policy-delta3/R12.md
[prereg]: https://github.com/Okkama-lang/okkama-research/blob/a275383ee626b6cb07878bb2d527d4a8707f6ac3/methodology/payment-pilot-preregistration.md
[human]: https://github.com/Okkama-lang/okkama-research/blob/9914c3c4e780d6a424d0347cbfbe4a10370e9b87/methodology/human-study/protocol.md

[go-r12]: https://github.com/Okkama-lang/okkama-research/tree/f11ffc08da96d93ef88b572458e762fb2bc509c2/case-studies/payment/calibration/go-delta3
[java-r12]: ../case-studies/payment/calibration/java-delta3/README.md
