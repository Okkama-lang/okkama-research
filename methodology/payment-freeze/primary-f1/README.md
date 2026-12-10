# Primary payment pilot: adaptation lock

This digest-only lock binds the nine candidate first-attempt patches,
the corresponding control and command receipts, and the single reviewed
symmetric remediation. It builds on [F0](../primary-f0/f0.json)
and uses [the fixed primary run and tally procedure](../primary-f0/primary-run-and-tally.md).
The candidate worked from the task packet without access to the evaluator
packet. Patches and commands can disclose task content, so the public record
contains binding digests and dispositions rather than raw private material.
The same first-attempt bytes are retained for review; the remediation is a
separate artifact, not a replacement observation.

A passing public control is not a held-out result. Publication and the
custodian's evaluator-only access are separate recorded events. No oracle
bytes, nonces, or primary outcomes appear here. Indeterminate and failed
slots will remain in the nine-slot report rather than being replaced.
