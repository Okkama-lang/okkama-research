# Recurring billing B2: replacing a retry policy

Can a billing engine change collection policy without asking its consumers to change how they read invoices? This public-development calibration adds bounded payment retries to the recurring-billing case. It does not involve real monetary transactions.

Both candidates introduce one decision boundary. In Okkama it is the `CollectionPolicy` role; in Java it is an ordinary functional interface. The engine asks the policy for a decision only after a fresh eligible failure. The selected policy controls when or whether to try again, but the ledger still owns eligibility, replay, history and the upper bound on due days. Replacing RetryThree with RetryTwo is a configuration change in both implementations. The B1→B2 change itself is larger: it adds attempt history and due-date behavior without changing JSON keys and types. That distinction matters more than a count of changed files.

[Okkama sources and reproduction](../case-studies/recurring-billing/implementations/okkama-b2/) · [Java sources and retained captures](../case-studies/recurring-billing/implementations/java-b2/) · [Independent Python oracle](../case-studies/recurring-billing/oracle/)

## What ran

- Six T2 controls (62 typed receipts per implementation) cover late collection, exact replay, early success, RetryThree exhaustion, and the inclusive day-10,000 boundary. Java, the neutral Python oracle, and Okkama 0.7.4 in both Sparrow modes agree, including array order. The two policy variants on the same late input intentionally differ at the second failure: RetryThree schedules one more attempt; RetryTwo exhausts.
- Another 37 receipts cover B0 opening/replay, B1 proration and rounding, and the B0 guard. Okkama compared its original and B2 implementations in both modes. Java’s complete exact-capture rerun covered all 99 receipts across the ten fixtures.
- Both typed spies check that replay, guard failures and paid outcomes don't call the retry policy. This is stronger than observing that final invoice states agree.
- An earlier Java batch stopped on a T1b non-JSON line after two fixtures passed. The old helper did not retain the offending bytes, so the cause and semantic outcome are unknown. The rerun above used unchanged frozen production source and preserved the actual streams.

## What this does not establish

The Java author worked from the common spec and froze production source before reading T2. The Okkama author also authored the public calibration cases; the Python oracle was developed separately. All are AI-assisted development controls, not blinded primary data or human studies. The result demonstrates a working substitution seam in both designs. It does not show that roles are categorically better than interfaces, or that B2 was easier to implement or read in either language.
