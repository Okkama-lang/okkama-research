# Recurring billing B1 · can the original clients stay?

**Public calibration only.** This is an early second-domain control, not a held-out
language comparison or a finding about developer effort. The
[neutral domain](../case-studies/recurring-billing/README.md) changes one rule:
allow a plan switch inside an open billing period and charge each elapsed segment
at its applicable rate. Before B1 an interior switch is rejected. Old invoices
remain sealed and request replay must not recompute or double-apply a change.

## Matched public inputs and outcomes

A separate neutral Python implementation was written from the specification
before the T1 family was compared. The Java B1 source was also fixed before T1
fixture exposure. The Okkama candidate and the hand-authored T1 fixtures came
from the same workstream; do not describe them as independent of each other.
The root compared typed receipts and ordered event arrays. For Okkama the two
Sparrow modes also produced byte-identical stdout per fixture.

| Control | Expected observations | Okkama v0.7.4 JIT / interpreter | Java 21 | Python reference |
| --- | --- | --- | --- | --- |
| T5, unchanged B0 behavior | Opening/reopening, exact replay and snapshots | 12 / 12 each | 12 / 12 | 12 / 12 |
| T1a, B1 proration | 1,502 for switched cycle, unchanged sealed history, retries vs fresh switches | 13 / 13 each | 13 / 13 | 13 / 13 |
| T1b, rounding control | Three exact thirds sum to one minor unit; no line-by-line rounding | 7 / 7 each | 7 / 7 | 7 / 7 |
| T1c, original guard | An interior switch remains invalid under B0 | 5 / 5 each | 5 / 5 | 5 / 5 |

## What actually changed

- **[Okkama](../case-studies/recurring-billing/implementations/okkama-b1/README.md):**
  the domain gains typed accrual segments and sealed invoice lines; the ledger
  chooses the applicable switch rule and closes the period; wire code projects
  those already-calculated lines; config accepts B1. Arithmetic is not delegated
  to the wire layer.
- **[Java](../case-studies/recurring-billing/implementations/java-b1/README.md):**
  the period record gains immutable rate segments, the boundary engine seals
  invoice terms and the config accepts B1. These share one physical source file
  but represent distinct internal responsibilities.

Both candidates preserve command, receipt, event and read **wire shapes**. The
successful reply for an interior switch intentionally changes under B1; this
is a requirements change, not a private representation change. The two
projects partition source differently, so counting touched files in this case
cannot say which code is easier to maintain. There is no effort or timing
measurement here. B2 retry-policy evolution and B3 historical rate provenance
remain open for both implementations.
