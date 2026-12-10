# Research reports

- [First programme synthesis](research-synthesis.md), [по-русски](research-synthesis.ru.md).

## First report: when does an immutable transition help?

Read the [primary H2/H3 report and its verification receipt](payment-primary-h2-h3.md).
The [public calibration findings and repeat run](payment-evolution-pilot.md)
remain separately labeled and did not receive primary credit.
The [earlier draft](payment-evolution-pilot.draft.md) and
[Russian summary](summary.ru.draft.md) are retained as historical drafts.

- [Design and preregistration candidate](../methodology/payment-pilot-preregistration.md)
- [Code in five languages, build notes](../implementations/)
- [Public calibration and reproduction](../case-studies/payment/calibration/)
- [Successor and Rust diagnostics with source](../case-studies/payment/calibration/h2/)

### What the finished pilot report must contain

1. A short answer: what the successor rule caught, what cap changes preserved,
   and where ordinary immutable actions/projections were equivalent or better.
2. A table of every eligible paired result, including counterexamples,
   failures and unavailable cases, with exact artifacts and commands.
3. A separate accounting of language rules, optional tooling policies and
   runtime domain guards. Do not frame accepted historical snapshots as bugs.
4. Baseline and refactored source, immutable revisions and executable
   reproduction; include the sealed case commitment and its revealed inputs.
5. The independence and review record, limits of the sample, alternative
   explanations, and the next question. AI workstream separation must not be
   described as independent human or external replication.

### What follows the pilot

The [research epic](https://github.com/Okkama-lang/okkama/issues/1369) is larger
than this report. Track the semantic catalogue (including limits and equivalent
guarantees in other languages), recurring-billing replication and role
composition, formal analysis, runtime cost, and human comprehension separately.
Each needs its own observable acceptance criteria and properly scoped claims.
Use a synthesis report after those tracks are measured or explicitly marked
inconclusive. Recruiting or collecting data from developers needs a separate
study setup and consent; incomplete human work must not be inferred from AI
case studies.

## Additional calibration reports

- [Recurring-billing proration on Okkama and Java](recurring-billing-b1.calibration.md)
- [Refund-policy substitution across five implementations](refund-policy.calibration.md)
- [Finite-client representation-independence model](../formal/finite-client-trace-independence.md)
