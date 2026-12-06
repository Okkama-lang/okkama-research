# H3 paired stored-totals baseline candidate

Public-source-only candidate for eventual F0 integration, not the F0 seal
and not scored evidence. Contains no representation refactor, task packet,
holdout, evaluator answers, or private input. This is the original baseline
under both read mechanisms, before exposing or attempting any scored change.

## Source and treatment

- Public source revision: `Okkama-lang/okkama-research@06b8b34a7d510675f64c4c9eac856d78af0ad66d`.
  Cap producer is the original `implementations/okkama/ledger.ok`; the
  projection producer is exactly that source plus
  `case-studies/payment/calibration/okkama-projection/ordinary-projection-baseline.patch`.
  The `okkama-cap` calibration describes the original producer. Neither
  arm applies a representation-change patch.
- Both store `authorized` and `captured` and preserve immutable journal,
  status, private payment successor, immutable payment map and replay index,
  exception-free typed domain outcomes, and write validation order. Replay
  keys identify (payment, key); the typed payload and timestamp determine
  matching replay, including unsuccessful writes. Both post at most the initial
  authorization decision plus one terminal movement, full capture or expiry.
  Authorization's reported state uses either the cap or a status action.
- The projection arm deliberately materializes narrow immutable observations.
  No leaky blanket property access or requirement to return private journal
  objects; read-only actions expose only selected values. Both arms may implement
  compatible non-propagating fixes under the same rules in later phases.
- The public setup patch changes the projection arm's access syntax and
  types once, before freeze. A second setup step symmetrically extracts
  existing reads/serialization to typed `*_consumer.ok` compilation units.
  Units share Okkama module `payment_pilot`; no new inter-module visibility
  enforcement is implied. `membership_consumer.ok` is byte-identical across
  arms. `main.ok` now delegates to the three objects and `wire.ok` keeps
  shared enum serialization/write serialization. Neither producer was edited
  by extraction. The setup is not an edit count.
- Candidate lock set: both arms' `summary_consumer.ok`,
  `timeline_consumer.ok`, `membership_consumer.ok`, together with the
  supporting `main.ok`, `wire.ok`. Lock original `ledger.ok` as the base
  revision; it is not prescribed as immutable in a future storage adaptation.
  Lock file bytes, not just signatures. The consumer subset is in
  `CONSUMERS.sha256`; full candidate inputs are in `SHA256SUMS`.

## Typed observation contract

| Observable | Cap | Immutable projection |
|---|---|---|
| Single summary | `payment::Summary : Payment::Summary` | `Payment.summary() is PaymentSummary` |
| All summaries | `Ledger.summaries() is @Payment::Summary` | `Ledger.summaries() is @PaymentSummary` |
| Summary reads | `::payment : string`, `::state : PaymentState`, `::authorized : int`, `::captured : int`, `::refunded : int` | `payment() is string`, `state() is PaymentState`, `authorized() is int`, `captured() is int`, `refunded() is int` |
| Ordered movement sequence | `Payment.timeline() is @Movement`; each element exposes `event::Observation : Movement::Observation` | `Payment.timeline() is @MovementObservation` |
| Movement reads | `::key : string`, `::at : int`, `::state : PaymentState`, `::amount : int` | `key() is string`, `at() is int`, `state() is PaymentState`, `amount() is int` |
| Membership/read dispatch | `Ledger.payment(id is string) is Maybe<Payment>` | same |

Both use `PaymentState = (authorized, declined, captured, expired)`. Both
summary consumers accept `Payment` for one read and `Ledger` for all:
`one(payment is Payment) is Json`, `all(ledger is Ledger) is @Json`.
Timeline consumers use `ordered(payment is Payment) is @Json`. Both membership
consumers use `read(ledger is Ledger, id is string, step is string, operation is string) is Json`;
the validated adapter invokes it only for summary and timeline. A missing payment
returns `unknown_payment` for either; membership is not a new wire operation
and does not expose the map or add a method. Consumers do not construct
observation values or require storage access, identity, equality, mutation,
or a transferable serialization of an Okkama cap. The cap producer does
return a typed `Movement` in the timeline API, so both that return type and
its used `Observation` cap are explicit compatibility constraints, not
evidence that the private journal representation is type-invisible.
Projection constructors and internal actions from public setup remain in
the producer, not consumer dependencies.

Summary amounts are the authorized total (0 for a declined payment),
captured full amount or 0, and refunded 0 (baseline has no refund). A timeline
event amount is the movement amount (the original requested amount on the first
decision even when declined; full amount on capture; 0 on expiry). The
internally named movement `state` serializes as wire `kind`. Timeline is
ascending by (timestamp, then key), implemented by sorting key first, then
stably sorting timestamp; journal insertion order is not required.
All-summaries is an unordered set of unique payment IDs; only the public
comparator may ignore its array order. Exact raw G01 bytes are nevertheless
checked as an extra same-toolchain reproducibility control.

The adapter queries the particular immutable ledger version read from the
cell for that command, before any subsequent write. A cap reads an owning
version's exposed values, not the latest object reachable through an
unrelated successor; ordinary objects materialize selected values at
creation. The typed consumers read immediately and do not keep references
across commands. Do not infer the same ownership, allocation, retention,
lifetime, storage sharing, performance, or independently storable type from
wire parity. Old versions, long-lived handles, other backends and performance
are not tested here.

## Reproduce the baseline calibration

Use the official [Linux x86_64 Okkama v0.7.4 release](https://github.com/Okkama-lang/okkama/releases/tag/v0.7.4),
tag source commit `ff74aa0aaf2ef922e3928179ca26634ef4c72faf`. Check the
archive before extracting: `b1d3fcaadaf85dc36bd73bc78ff39e679734f57b3088e0902baf8ad4324150c2`.
The runner checks both binary digests; use the complete package for its
release stdlib and data, not two binaries mixed with another installation.
Use Bash, Python 3 and GNU coreutils.

```bash
printf '%s  %s\n' b1d3fcaadaf85dc36bd73bc78ff39e679734f57b3088e0902baf8ad4324150c2 okkama-0.7.4-linux-x86_64.tar.gz | sha256sum -c
tar -xzf okkama-0.7.4-linux-x86_64.tar.gz
bash /path/to/candidate/run.sh "$PWD/okkama-0.7.4-linux-x86_64" "$PWD/g01-check"
```

The runner validates source/input digests, formatting, typed source, SPB
build and verification, the public G01 comparator and exact raw stdout
in all arm × engine combinations. `SPARROW_CORE_INTERPRET=0` is JIT and
`=1` is interpreter. Captured observations are in `evidence/g01/`.
Archive/binary identities are copied from and independently matched against
the original public calibration. The public comparator is used only against
the unchanged public G01, not passed to either executable.

G01 includes timestamp ties (key decides) and out-of-order timestamps
(timestamp decides regardless of journal insertion order). It has a summary
replay check but does not exercise every legal membership or lifetime case.

## Still outside this candidate

This is not a seal, preregistration, adjudicated eligibility check, independent
review, or evidence of any scored H3 effect. F0 still needs the project's
immutable protocol, whole-study candidate revisions/artifact identities,
reviewed acceptance-oracle interface and analysis commands, full allowlist and
scope/exclusions, separately committed canonical evaluator packets, and actual
publication before any task packet is opened. No F1 patches or scoring were
prepared. Public G01 alone cannot establish equal eligibility for unseen
changes or general observation stability.
