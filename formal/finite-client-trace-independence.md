# Representation independence for finite payment-client traces

**Status:** theorem about the explicit deterministic model below, plus a
synthetic counterexample when its observation vocabulary grows. Not an
Okkama type-system soundness theorem, a claim of full contextual equivalence,
or a scored research result.

The [public H3 Δ2 calibration][delta2] changes stored totals into totals
derived from movements. The tested cap and deliberate immutable-projection
arms both preserve their declared client sources and G01 outputs (eight
before/after × arm × engine observations with identical bytes). The
[stored-totals baseline][baseline] pins summary, timeline, and membership
consumer files as a candidate for later work. Neither artifact proves a
universal relation. The purpose of the model is to say exactly what someone
would need to prove, for a specific representation change and client class,
beyond passing such checks.

## 1. Machines, commands and allowed observations

Let L and R be two sequential, deterministic machines for the same abstract
payment contract. Each has a possibly different private state space and an
initial state. For any well-formed command in the common input language and
every reachable state in scope, a machine terminates with one response and
one next state. There is no scheduling, ambient nondeterminism, external store,
or other independent source of effects in this model. An application error
is a tagged response (not an assumption that all runtime exceptions are
caught). The runner's logical request/response standard is modeled; I/O,
time, and allocation are not.

Writes are typed commands using a payment id p, caller key k, and normalized
payload q, which includes the operation, amount, and bound timestamp where
applicable. Both machines use the same normalized equality over q. The
current request's correlation identifier is outside this payload: the adapter
can echo it on a replay without changing the saved semantic verdict. Reads
are single summary, ordered timeline, or all-summaries; the query interface
also fixes the missing-payment behavior. Membership means presence as
observed at those interfaces, not an enumeration of private map buckets.

Define N(response) by the public observation vocabulary:

- A write has the same returned success/error tag and fields, including
  returned totals or reasons when part of the contract. On reads, the scope
  includes logical status, authorization, capture, and refund totals, not
  opaque memory addresses or a reference to the producer.
- A timeline is an **ordered** sequence of complete public event records.
  Compare position by position, preserving cardinality and public keys,
  timestamps, kinds, and amounts. Both timestamp ordering and its key tie-breaker
  are part of the contract, not implementation details.
- All-summaries is an **unordered set by payment id**, not an arbitrary
  projection that drops duplicates. Before comparing values keyed by id,
  require that each reported id occurs at most once in each response. A
  duplicate makes the output invalid; same-member normalization cannot make
  an invalid output equal to a valid one.
- None of the equivalences is defined by textual JSON property order.
  Malformed output and wrong schemas are not accepted as observationally
  equivalent valid responses.

A client selects each next command using only its prior normalized trace and
its own immutable local data; it may stop, return a final value, or emit a
distinguishing result computed from that trace. The theorem covers finite
adaptive clients, not merely a pre-written input script. The typed cap and
projection clients may need distinct **initial** implementations of the shared
logical vocabulary. “Unchanged consumer” is within each arm across the
representation change, not identical Okkama access syntax across arms.

## 2. Simulation obligation

Choose a relation R(s, t) between left and right private states. A common proof
strategy is equality of the logical abstraction: payment membership, status
and totals; complete exposed movement history; and a replay cache mapping
(p,k) to (q, saved verdict). A relation that equates only visible totals is
usually too weak: two states with identical summaries may answer a replay
or timeline differently. Sharing, wrappers, indexes, or hidden data may
differ if they are irrelevant to these obligations.

Require the following for states reachable in scope:

| Obligation | Required correspondence |
| --- | --- |
| Initialization | R(s₀, t₀). Any pre-existing payments and cached verdicts must have the same logical interpretation. |
| Fresh successful write | Related states receiving the same well-formed command produce the same N(response); they have corresponding status/totals and post exactly the movements prescribed by the common contract. They add matching saved payload+verdict records. Their successors are related. |
| Fresh rejected write | Both produce the contract's same refusal (including guard precedence), make no payment transition and append no movement. If the contract caches fresh failures, they add the same saved payload+verdict. Their successors are related. A rejection is **not** generally a whole-ledger stutter. |
| Exact replay | Lookup identifies the corresponding (p,k) and the same q; both give the cached verdict with the **current** request's correlation metadata. Neither revalidates, invokes a policy again, changes a payment, or appends an event. The replay-observable state remains related. |
| Conflicting replay | A present key with a different q produces the same conflict response and does not replace the original receipt or append an event. Next states are related. |
| Read | Corresponding reads produce the same valid N(response), including missing-payment behavior, timeline order and duplicate-free summary membership. Reads preserve the relation on next private states, even if an unobservable cache changes. |

These are premises for each command class, not claims about the released
runtime proved merely by choosing a relation. A new refund policy, different
normalization, or a mutation to the contract is not a storage-only refinement.
If observable calls have external effects, those effects must be included
in the correspondence or excluded explicitly as here.

## 3. Proposition and proof

**Proposition.** Under the assumptions and obligations above, the two
machines produce equal normalized observation traces for every finite
client in the allowed class. Moreover, after each command the pair of
states remains related. In particular a client restricted to this vocabulary
cannot discriminate solely because the underlying storage representation
changed.

**Proof.** Induct on the number of commands. At zero steps the traces are
empty and initialization supplies R(s₀,t₀). Assume the normalized prefixes
agree and the states are related. The same client has the same local input
data and prior observations; it either stops on both sides or selects the
same next command. The command falls under one obligation in the table
(including the corresponding hit/equality classification for a replay).
That obligation gives equal valid normalized responses and related next
states. Appending equal responses preserves the trace invariant. Induction
yields the result at every finite stopping point. Any final value calculated
by this client solely from the normalized trace and its unchanged local data
therefore also agrees. ∎

## 4. Small counterexample when observations change

Consider two versions with the same successful authorization of 100 recorded
at key a and full capture of 100 at key b. A possible abstract trace is:

| Operation | Both responses in the original vocabulary |
| --- | --- |
| Read summary | captured; authorized 100, captured 100, refunded 0 |
| Read timeline | a: authorized, amount 100; b: captured, amount 100 (ordered) |
| Repeat capture with the same key and payload | Cached captured verdict; no new movement |

L stores the authorized/captured scalars; R reconstructs them by folding the
journal. For this illustration, take each initial state to be empty and give
both versions the same logical transition and cache rules. The two
representations decode to the same abstract state after these operations.
Now extend the language with a hypothetical observer `storedCapturedField()`
which reports whether a private captured-total scalar is maintained. L answers
true and R false in the related captured states. A one-read context after
the two updates distinguishes them. The original theorem is not contradicted:
the new observer fails the read obligation. This observer is deliberately a
model-only boundary probe; no such Okkama language or OS operation is assumed.

## 5. What would invalidate or extend the claim?

- **Identity and equality:** value-level protocol equality is not object
  identity. A view and two identical snapshots can give different aliasing
  observations in a richer client. If a legal typed equality or identity
  operation is added, prove a relation that preserves its result or retain
  the narrower vocabulary.
- **Lifetime and ownership:** immediate reads from an owning version do not
  establish that a cap may outlive that owner, or that a materialized value
  has identical retention/allocation behavior. Include surviving handles,
  use after task exit, and permitted observations of release only under a
  separately modeled lifetime and resource protocol.
- **Roles:** equivalent answers on this observer do not entail substitution
  through richer roles. A new role's exposed actions and any behavioral
  obligations on inputs, results, errors and effects must be added to the
  relation; matching declared signatures is not sufficient.
- **Effects and time:** logging, persistence commits, exception effects,
  concurrency, callback ordering, allocation or timing can distinguish
  machines whose logical reply traces agree. This proposition requires
  sequential terminating commands and makes no resource/OS/security claim.
- **Evidence:** output equality of two finite G01 runs is evidence about
  those runs. It cannot establish the quantified obligations in Section 2,
  prove arbitrary Okkama compilers sound, or infer maintainability across
  users. Code compatibility, trace behavior and other properties require
  separate observations and evidence.

[delta2]: https://github.com/Okkama-lang/okkama-research/tree/f4e632e081b6c469f760f8b10b06779cca9e6918/case-studies/payment/calibration
[baseline]: https://github.com/Okkama-lang/okkama-research/tree/34ec59372bd73ca0efed04d3fbe66b640bf0d3c4/case-studies/payment/h3-baseline
