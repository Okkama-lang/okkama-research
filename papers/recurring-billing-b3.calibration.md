# Recurring billing B3: change the price, not the past

Suppose a customer starts a trial on day 36, a new price takes effect on day 40, and another on day 42. The trial ends on day 41. If the billing clock jumps straight to day 44, the correct price is the one effective on day 41, neither the signup price nor the price on day 44. Once an invoice is issued, a retry must not re-price it.

[Okkama code, tests and raw outputs](../case-studies/recurring-billing/implementations/okkama-b3/) · [Java code, tests and raw outputs](../case-studies/recurring-billing/implementations/java-b3/) · [Python reference model](../case-studies/recurring-billing/oracle/)

## Where the change landed

| Boundary | Okkama | Java |
| --- | --- | --- |
| Catalog and effective-date lookup | New typed immutable `Catalog`; scans the ordered rates from newest to oldest, distinguishing unknown and not-yet-available plans. | New `PlanPrices`; defensively copies a navigable map and uses `floorEntry`. Service code keeps unknown and not-yet-available distinct. |
| Billing decisions | The ledger selects by the actual transition date. Config parsing now admits multiple versions for B3. | The corresponding start, conversion, renewal and switch paths select by the actual transition date. Validation admits multiple versions for B3. |
| Stored quotes, retry, and readers | Existing accrual and invoice views already carry quoted versions and amounts. Wire projection and retry-policy sources are byte-identical to B2. | Existing immutable accrual segments and sealed invoice terms already capture prices. Retry-policy and wire schemas do not change; the adapter, pricing and service are in the same Java source file. |
| Fixtures | Three new B3 inputs check new behavior. The ten old input fixtures keep their original revision/policy pairs. | The same three new and ten old inputs; independent compiler/runtime checks and additional malformed-catalog tests. |

Neither implementation needed a new reader-facing field. That is evidence for the common interface design, not an Okkama-specific win: B0–B2 already included a versions array in catalog configuration, restricted to one day-zero entry at those revisions, and exposed version and unit price on sealed invoice lines. The meaningful differences in this slice are how effective-date lookup is expressed and where the code changes, not a file count or speed ranking.

## What ran

- **T3 (21 receipts):** later prices and late collection leave previously sealed invoice totals of 1502, 2002, 2401 and 2401 unchanged. Old receipts replay without being updated to current prices.
- **T6a (9):** trial conversion selects day 41's price even when processed in a jump to day 44. A cached refusal stays a refusal after the catalog date passes.
- **T6b (14):** switches at the effective date and renewal at day 65 select the correct versions, not the price at the later jump target (day 67). Historical segment rates and the sealed amount 2467 stay intact.

All 44 typed receipts, including ordered arrays, matched on Okkama 0.7.4 in both Sparrow modes, Java 21 and the separate Python model. Okkama and Java also passed 99 prior B0–B2 regression receipts apiece (per engine for Okkama); both retained their retry-invocation controls. Java production source was frozen before the shared B3 cases were opened; this is procedural separation within an AI-assisted project, not external replication. The cases are public development checks, not held-out payment results or a human maintainability study. No timings were taken.
