# Rust H2 typed-source calibration (R arm)

Run `bash run.sh && python3 verify.py` in this directory with Rust 1.89.0
installed through rustup. No cargo dependencies. Same source, edition 2024,
shared-borrow capture, and flags other than `-D unused-must-use` in both policies.
The optional ownership-consuming or typestate API is not included. The small
model is pure and scoped to synchronous, full capture; its events count is a
snapshot field, not evidence about a backing database, concurrency or independent
ledger persistence.

The model is intentionally comparable to the Okkama H2 calibration: capture
takes an authorized 100-unit payment with one prior event and returns a fresh
captured payment with two events. Observation checks the actual captured amount
and prints the snapshot phase and event count. H2-02's `RefCell` changes the
holder, not the Payment; replacement happens only after the shared borrow ends.

| Case | Default policy | Explicit deny |
| --- | --- | --- |
| H2-01: read valid old history | Accepted; captured current, authorized audit | Same |
| H2-02: bare Result discard | Warned; accepted; stale authorized current | Rejected by the configured lint at the capture statement |
| H2-02: ordinary unused observation | Accepted without diagnostic; captured current | Same |
| H2-03: observe result, publish old; explicit `let _` discard | Accepted, stale authorized current | Same |
| H2-04: repeat capture on captured | Accepted source; dynamic invalid_state; captured snapshot unchanged | Same |
| H2-05: capture exceeds authorized | Accepted source; dynamic exceeds_remaining; authorized snapshot unchanged | Same |
| H2-06: use both values but publish old | Accepted; stale authorized current | Same |

All valid controls compile and run exactly under both policies. The first
observation on H2-02 is a standard Result lint, not type/ownership exclusion or
a payment-specific guarantee. The explicit discard and observable stale-use
cases are separate and do not claim a corresponding Okkama wildcard syntax.
Raw diagnostics, output, exact commands, source hashes and exit statuses are
saved under `artifacts/`; binaries are disposable. These constructed cases are
calibration, not comparative scoring, defect frequencies, or a language
ranking.
