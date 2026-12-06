# Refund policy substitution across five implementations

**Calibration, not a scored result.** The same [G03 commands](../case-studies/payment/fixtures/)
are run under AllowEligible and a per-refund limit of 30. A valid limit
rejection can change the refund verdict; it cannot change the prior payment
guards or introduce a policy call on replay. The accepted totals on this
trace are 61 without the limit and 30 with it.

| Implementation | Policy seam |
| --- | --- |
| [Okkama](../case-studies/payment/policy-delta3/R12.md) | A nominal role; build selects the composition module |
| [Go](../case-studies/payment/calibration/go-delta3/README.md) | An ordinary injected function selected at launch |
| [Java](../case-studies/payment/calibration/java-delta3/README.md) | A functional interface selected at launch |
| [Rust](../case-studies/payment/calibration/rust-delta3/README.md) | A trait with enum-backed selection at launch |
| [Scala](../case-studies/payment/calibration/scala-delta3/README.md) | A typed SAM policy selected at composition |

Both policy arms in each implementation matched all 11 public G03 receipts.
The G02 allow-policy check matched 15/15, and policy-observation controls
recorded exactly the eligible amounts 31 and 30 on G03, not repeated calls
on those cached replays. The inputs, expectations and visible behavior are
shared; tests don't require identical internal scheduling, allocation,
overhead, or policy packaging.

All five can keep selection out of the domain decision path after the
composition seam exists. This supports equivalence for this scenario.
It does not establish how much work it takes a team to create the seam,
nor that a mechanism improves composability in every larger architecture.
The first public pilot separately compares successors and observational
boundaries. It must not count this public control as a new primary case.
