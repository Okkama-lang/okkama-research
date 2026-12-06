# Successor use is not currentness
Status: a proved non-implication in a small model, with source-level calibration
evidence. Not a complete formalization of Okkama or a compiler-correctness result.

## Reference boundary

[Okkama v0.7.4 language reference, §3.4](https://github.com/Okkama-lang/okkama/blob/ff74aa0aaf2ef922e3928179ca26634ef4c72faf/docs/agents/language.md#34-successors-and-rebinding)
says that a successor stages field replacements and returns a new object; reads
inside the successor see the old receiver. A failing successor produces no new
object and leaves the receiver as it was. A successor result must be used;
returning, passing, storing, calling on, and rebinding are documented uses.
These statements distinguish ordinary use from a domain-specific act such as
selecting the authoritative current value; the latter is not a language keyword.

In the public [v0.7.4 calibration](https://github.com/Okkama-lang/okkama-research/tree/06b8b34a7d510675f64c4c9eac856d78af0ad66d/case-studies/payment/calibration/h2),
the selected successor rejects the bare discarded call and a particular
unused binding named underscore. The [stale snapshot specimen](https://github.com/Okkama-lang/okkama-research/blob/06b8b34a7d510675f64c4c9eac856d78af0ad66d/case-studies/payment/calibration/h2/okkama/cases/h2_06_stale.ok)
compiles, observes both snapshots, but designates the old one as current. Here
“current” is a label passed to a synthetic observer, not a database write.
The [recorded output](https://github.com/Okkama-lang/okkama-research/blob/06b8b34a7d510675f64c4c9eac856d78af0ad66d/case-studies/payment/calibration/h2/evidence/S-h2_06_stale.run-jit.stdout)
is a check on the model's intended boundary, not a proof of all compiler paths.

## Sequential snapshot fragment

Let V be immutable records with a common type. Distinguish snapshots by their
observable fields, not by JVM/VM identity. Fix an update U(v,a) which either
fails with an error or returns f = v ⊕ d. Here d is a finite map of staged
replacements; the body computed d using the old receiver v, and right-biased
override changes only the named fields. Assume pure guard/computation and
immutable field content for this model. Don't assume exposed authority, and
do not assume that old variable names become invalid after an update.

State is (ρ, c, τ), where ρ maps local names to snapshots, c holds the last
value designated as current (or an initial snapshot), and τ is a sequence of
observation events. The abstract audit observer and current observer model
actions with separate meanings, not built-in primitives. A second state Δ
tracks unfulfilled result-use obligations. Let x be fresh for an update, and
y an already bound name. The model admits the following rules:

| Command | Normal state effect | Obligation effect |
| --- | --- | --- |
| x := succ(y,a), with U(ρ(y),a) = f | Bind x to f, leaving y and c unchanged | Add x to Δ |
| audit(x) | Append Audit(ρ(x)); leave c unchanged | Remove x from Δ if present |
| current(x) | Set c = ρ(x), append Current(ρ(x)) | Remove x from Δ if present |

Both observers must evaluate their argument; no change to ρ is implied by
either. Removing a pending item is idempotent and does **not** prevent further
reads of the name. A straight-line terminating execution is accepted by the
abstract use discipline when Δ is empty at its exit. Failure of U aborts
without binding x or adding an obligation; no try/catch, branching, loops or
exceptional path analysis is modelled. This path bookkeeping expresses a
minimal successful-use requirement for the fragment, not Okkama's exact
static checker or linear/affine typing. It does not specify which arbitrary
stores or function calls real Okkama deems a legal discharge.

## Proposition: use does not imply publication

Let there be a successful update U(v,a) = f with f observably different from v,
and a bound name before = v. The use discipline admits a program that
finishes with c = v, even though its successor result is used and even though
its trace contains no Current(f). Therefore, unconditional publication or a
“current must be the latest successor result” rule does not follow from the
use discipline alone.

Proof. Start with Δ = ∅ and execute:

```text
after := succ(before, a)
current(before)
audit(before)
audit(after)
```

The first step binds after = f and sets Δ = {after}, without modifying before.
The second sets c = v and adds only Current(v); it leaves Δ unchanged since
before is not pending. The third adds only Audit(v). The fourth adds Audit(f)
and discharges after. At exit Δ = ∅ and c = v. The sole Current event in
this trace is Current(v), so Current(f) never occurred in the execution.
This witnesses the claim. In contrast, omitting all uses of after leaves Δ
nonempty in this model and fails its exit check. ∎

If the application defines “current” differently from last designation,
the proposition applies only to the designated snapshot. To guarantee a
business commitment, specify a separate protocol (for example, require that a
particular endpoint accepts an expected version and commits its replacement
atomically); neither this model nor the tested use obligation proves that
protocol. An old snapshot can be perfectly correct as history and incorrect
only when offered as the current value under a suitable contract.

## Limits and next lemmas

- Noninterference with a pure old receiver does not establish deep
  immutability of arbitrary referenced objects. Even an implementation that
  never mutates its record fields could refer to a cell, resource or other
  observable state outside V. The abstraction neither specifies their
  lifetime nor erases shared effects.
- A failed computation in this fragment cannot install a result. It does not
  imply rollback of I/O, native/foreign state, side effects preceding a throw,
  storage transactions, or other tasks' work. No concurrency, alias graph,
  resource cleanup, or equality laws are proved here.
- Caps: define clients whose only observations are via a read-only projection.
  Exhibit a simulation relation on old and refactored representations:
  initial states are related, matched transitions preserve the relation
  including failure, and observations agree. Induction on finite sequential
  client traces then yields observational agreement under those assumptions.
  Treat materialization/time, exceptions, and lifetime explicitly before
  broadening observations. Repeat with an ordinary projection as a control.
- Roles: start with a finite interface and an observation relation restricted
  to role-visible calls/results. A substitution result requires each
  implementation to satisfy the same behavioral contract; method signatures
  alone do not prove that premise.
- Equality: extend the observation vocabulary only after pinning the actual
  compiler rules, and model admissible comparisons separately from their
  evaluation. Equality and any representation-revealing observation can
  invalidate a relation that was adequate for a cap-only client.
