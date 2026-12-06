# H2 · Successor result and transition semantics: typed-source calibration matrix

**Draft for review, not preregistered. No candidate below has been compiled or run
for this matrix.** This is a proposed typed-source experiment separate from the
JSONL payment protocol. G01 stays a dynamic behavior/calibration check, and no
typed-source diagnostic can substitute for it.

## What the sources already say

- The [Okkama v0.7.4 reference at the pinned release commit, §3.4](https://github.com/Okkama-lang/okkama/blob/ff74aa0aaf2ef922e3928179ca26634ef4c72faf/docs/agents/language.md#34-successors-and-rebinding)
  specifies that a successor stages field updates and returns a new object; reads
  of the receiver see its old fields and its declared result can be returned,
  passed, stored, used as receiver, or rebound. A bare discarded successor call
  is documented as a semantic error. Its failing successor example's program
  also has an unrelated illegal integer rebind, so the new negative must isolate
  **only** the discarded result. Its positive example already observes both new
  and old immutable snapshots. A failing successor produces no new object.
  None of these statements implies affine payment references, state-indexed
  availability of actions, or a stale-write check.
- The Rust [Reference on `must_use`](https://doc.rust-lang.org/reference/attributes/diagnostics.html#the-must_use-attribute)
  specifies a lint on selected expression statements, including an attributed
  type/result or attributed function. Rust's [warn-by-default lint listing](https://doc.rust-lang.org/rustc/lints/listing/warn-by-default.html#unused-must-use)
  shows `Result` warning on bare discard and suggests `let _ = …` for
  deliberate ignore. The [rustc lint-level documentation](https://doc.rust-lang.org/rustc/lints/levels.html)
  distinguishes a warning from deny/forbid. A denial is an enforceable build
  setting, but **not** rejection by Rust's type/ownership semantics. Record
  forced and ordinary settings separately, not as different languages.
- Rust [ownership move behavior](https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html#ways-variables-and-data-interact-move)
  can reject reuse of a moved, non-Copy value when an API takes ownership. That
  is a different API with a capability/aliasing tradeoff, not proof that all
  still-owned snapshots have current business state. It is an optional,
  separately labeled arm with its own matched controls; never the baseline
  replacement.

## Paired arms and fixed contracts

**S** is one synchronous Okkama successor taking a payment and a requested
capture amount, returning its updated immutable form. **A** is the same Okkama
public model, but uses an ordinary action constructing a fresh immutable object.
Use equal guarded business logic, exception shape, and observation API. S vs A
is the primary result about successors. Use local binding/shadow-free fresh
names so A is not inadvertently rejected by Okkama's separate rebinding rule.
Only the optional S REBIND control uses `payment = payment.captured(...)`.

**R** is an idiomatic Rust non-Copy immutable model with a shared-borrow receiver
and a returned payment in `Result<Payment, DomainError>`. Run `rustc` defaults
and `-D unused-must-use` as distinct configurations against the same source, not
against altered domain or heap code. Direct `Result` retains its existing
`must_use`; an additional attribution control on an infallible transition is
valid only as a **separate** microcase, not as a weakened replacement for R.
R-T (owning receiver, possible typed state) is optional and separately scored.

Use a 100-unit authorized payment as fixture, with `capture(100)` succeeding
and `capture(101)` reporting `exceeds_remaining`. A 100-unit captured payment
must reject a fresh capture as `invalid_state`. Tests never provide persistence
or concurrency implicitly. All operations below are **pseudocode** specifying
paired cases, not snippets asserted to compile on any version.

## Matrix (same modification and observation in every applicable arm)

| ID | Valid compiling control | One intentional variation | Classified observation / falsification |
| --- | --- | --- | --- |
| H2-01 · Old snapshot | Bind a new `after`, verify it is captured, and retain `before`. | Add an observation of `before` as authorized history, preserving the successful capture. | Both observations must be correct. Any assertion that successors prohibit reading old snapshots is falsified by this valid run. Reading history is not a defect or stale *use as current*. |
| H2-02 · Bare drop | Bind `after` and pass it to the typed observer, asserting captured. | Remove the assignment of the result to the current value; leave the transition expression as a bare statement and keep downstream code reading current. Implement with a shared explicit holder/helpers if needed to avoid A's rebind restriction, or use equally minimal branch-local names with the same observation. | Expected, not observed here: S rejects at the dropped expression for successor-use semantics; A may accept and show wrong prior state; default R may warn but accept, while R deny may fail solely on that lint. If S accepts the exact dropped call, or its valid control fails, no hard prevention credit; if A rejects for the intended independent mechanism, report static parity. |
| H2-03 · Explicit discharge | Bind or pass the next value to a typed sink which observes it as captured; also publish that value as current. | Keep that typed observation/sink, but publish `before` as current. In an independent discard subcase, Rust uses `let _ = capture(...)`, then publishes `before`; do not assume there is equivalent Okkama wildcard syntax. | Passing/observing a value is result use, not proof of propagation. A case that compiles but publishes authorized is accepted/incorrect, even if rustc deny is enabled. Rust explicit discard can suppress `unused_must_use`; record other diagnostics distinctly. If Okkama supports an explicit discard form on this pin, distinguish actual rejection for no use from a parser error. |
| H2-04 · Unavailable state transition | Perform full capture on the authorized fixture using the same API. | On an already captured fixture, call the same action with the same amount, use its result as the API expects, and catch/inspect the specified domain error. | For one nominal payment type and a guarded action, expect dynamic rejection with no new state/event; measure, don't infer static prevention from S. Optional R-T must reject the action for the correct type/ownership reason or report an invalid row. For dynamic ingress, all arms must separately implement the specified runtime behavior. |
| H2-05 · Partial or failed update | Run an accepted full capture and observe both old and new states. | Request 101; check `exceeds_remaining`, starting current value unchanged, and no new ledger event. Optionally pair a documented successor that stages a field before throwing with an equivalent ordinary action constructing then discarding a tentative update. | Both guarded arms may dynamically preserve the invariant. A thrown error with a committed state or event is a failure, not prevention. Keep matching precedence and error shape; do not treat a domain failure as compiler rejection. |
| H2-06 · Stale current without unused result | Have an observer or publish call read the new snapshot as current; return the old snapshot to an independent audit observer. | Swap only which snapshot is handed to the current observer. Both values are genuinely used; all calls remain same-type. Also report an optional equal repository-version guard that rejects stale publication before a write in both arms. | An ordinary wrong "authorized" view is accepted/incorrect if permitted; a protective shared version check is dynamic parity, not a successor warranty. If S statically rejects this variation for the stated reason, record evidence, then identify the rule responsible; do not assume. |

For H2-02 take an independent control with a harmless unused non-transition
expression allowed by the pinned policy if practical. This distinguishes a
specific successor-use rule from an unrelated blanket expression/lint rule.
For explicit discharge avoid using a vacuous, unobservable helper as the only
control: the typed sink must verify a real field of the resulting value. For
same-type state guards use both references before/after, not syntax which
deliberately consumes ownership in only one arm. Keep transport, async future
handling, constant evaluation, and dead-code paths out of this phase.

## Measurement, independence and decision rule

1. Pin exact source, compiler, Rust edition and flags, stdlib, and checker/run
   commands. Give each source a unique ID plus SHA; keep compile and run
   results (annotation/flag conditions, exit codes, untouched diagnostics with
   span, and observable expected/actual state/event count) separately. Freeze
   case pairs and expectations before scoring; actual diagnostic wording may
   vary, and the intended mechanism/span matter more than literal punctuation.
2. Run paired success controls first. A rejection is **statically excluded**
   only for the target compiler rule, not syntax, a missing import/method due
   to harness errors, mismatched type in the unchanged setup, or
   lint-as-error. Report the latter separately as **rejected by configured lint**.
   A successful compile with lint is **accepted with warning**, then classify
   the actual behavior. Other outcomes: dynamic rejection before commit,
   accepted/correct, accepted/incorrect, invalid/unmeasured.
3. For each validated paired defect, claim added successor prevention only if
   S moves A's incorrect acceptance or domain rejection to intended
   compile-time exclusion and the corresponding valid controls still work.
   If a control fails, report invalid/unmeasured; if both reject statically
   for the relevant mechanism, or both guard dynamically and preserve the
   invariant, report parity for that case. Record reversed or unexpected
   results. The old-snapshot control and explicit-use stale case bound the
   claim even if bare discard is excluded.
4. Any difference introduced by different constructors, an ownership-taking
   signature, state-indexed type, annotations, mutable cells, a version gate,
   or stdlib lint configuration is separately attributed. Do not equate
   compiler checks with proofs or general defect frequencies, and do not claim
   superiority from this small constructed matrix. Cases reused in fixture
   development remain calibration and are excluded from scored workloads.
