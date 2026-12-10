# Staged successor failure does not imply effect rollback

Public R15 exploratory model and compiler correspondence specimen
([research issue #1386](https://github.com/Okkama-lang/okkama/issues/1386)).
This is a counterexample to two overbroad inferences, not a proposed change
to Okkama or a type soundness claim.

## Claim audit

| Area | Existing public evidence | Still open |
| --- | --- | --- |
| Successors | [Use versus currentness](../successor-use-vs-currentness.md) proves non-implication in a sequential immutable fragment and points to a released-compiler example. | General correspondence with checker rules; branching, concurrent publication, transaction safety. |
| Caps | [Finite trace representation independence](../finite-client-trace-independence.md) proves a conditional simulation theorem; public H3 pairs compare declared observations for selected refactors. | Full contextual equivalence, handles over time, allocation/identity and extended observer contracts. |
| Roles | Nominal signatures and restricted calls are documented in the [v0.7.4 language reference][spec]; the cap proof calls out behavioral substitution as an extra premise. | Richer substitutability, including effect protocols; this case only demonstrates failure of inference from signatures alone. |
| Equality | The [v0.7.4 language reference][spec] discusses typed enum comparisons and no cap equality. The finite-trace proof compares normalized protocol values, not Okkama object equality. | No general public equality model or complete compiler crosswalk identified in the public formal directory. Pin exact version, separate admissibility from evaluation, then check laws only on admitted pairs. Do not read newer proposed ADT rules backward into this specimen. |
| Immutability with effects | The pure successor fragment expressly excludes external rollback. | The bounded witness below closes one counterexample, not the aliasing, exceptions, persistence or effect-semantics program. |

## Tiny model

Take integer snapshot `v` and external event list `T`. The syntax is a
single action `attempt(delta, rejects, logs)`, observed through a common
nominal role with `balance` and `rejected`. The model is sequential and
terminating. It excludes exception handlers other than observing this one
failure, concurrent actors, object identity, resource cleanup and I/O
failure. Its one external effect appends an event before the verdict.
Assume no runtime-wide transactional wrapper around that event.

1. Stage replacement `v + delta` locally; the old receiver is still `v`.
2. If `logs`, append `attempt` to `T` immediately.
3. If `rejects`, return the failure verdict with no updated receiver.
   Otherwise return a new snapshot of the staged balance.
4. Observe old balance, result tag/value and optionally the effect trace.

**Proposition.** An unchanged original receiver after failure does not
imply unchanged external event state. Matching role signatures and
value-only observations do not imply replacement equivalence for an
effect-observing client.

**Proof.** Choose two conforming producers Q and L with the same `v`,
`delta`, and `rejects=true`; Q does not log, L logs. By steps 1 and 3 both
leave original `v` and return the same failure with no new receiver.
By step 2, Q leaves `T`, whereas L leaves `T ++ [attempt]`. Observing
length or the final appended event distinguishes them because the
finite list grew by one. This single pair disproves both implications.
If the observation vocabulary hides the trace, this client cannot
distinguish the pair; if the role's **behavioral contract** requires
silence, L does not satisfy that contract in the first place. ∎

`model.py` additionally enumerates 36 scenario pairs (three starting
values × three deltas × two verdicts × two prior traces) and checks the
same classification in this fragment. That double-checks the executable
model; it is not the proof and it does not test all compiler paths.

## Released-language correspondence

The role-typed `Client.observe` calls the two producers in
[witness.ok](witness.ok). Each stages `units+1`, fails with the same
typed error, and after the catch its original balance is still 7.
The loud producer prints one additional line before that error is
caught. Output labels are emitted by the outer harness solely to
separate the calls; compare the first body’s observations with the
second's corresponding observations, excluding those labels. Exact output
including labels is frozen in [expected.txt](expected.txt). This is one
observable local stdout effect; it implies nothing about all exceptions,
native state, heap aliasing, or side effect ordering under concurrency.

```sh
bash run.sh /path/to/official-okkama-0.7.4-linux-x86_64
```

Use the [official release][release] package at source commit
`ff74aa0aaf2ef922e3928179ca26634ef4c72faf`; package SHA-256:
`b1d3fcaadaf85dc36bd73bc78ff39e679734f57b3088e0902baf8ad4324150c2`.
Runner also verifies both binary digests and expected source/model/output
digests, checks formatting, typechecks, builds and verifies the artifact,
and compares exact clean output on the JIT and interpreter. Both passed.
No elapsed or memory measurements were taken.

[spec]: https://github.com/Okkama-lang/okkama/blob/ff74aa0aaf2ef922e3928179ca26634ef4c72faf/docs/agents/language.md
[release]: https://github.com/Okkama-lang/okkama/releases/tag/v0.7.4
