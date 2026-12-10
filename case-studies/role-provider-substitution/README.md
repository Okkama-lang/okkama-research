# R14 supplementary role-substitution check

Public open check for [Okkama Research & Evidence #1385](https://github.com/Okkama-lang/okkama/issues/1385).
This is a small independent billing-policy replication, not a reconstruction
of the earlier modeled crossover, a human study, or a primary efficacy result.

## What the client depends on

A billing method accepts a nominal retry policy for one input: an attempt
ordinal. A provider returns a nonnegative day offset or a negative value
for exhaustion; billing translates that to the due day, or 0 for no retry.
The consumer does not depend on a concrete policy or edit its own source to
select a provider. This intentionally narrow interface does **not** encode
business constraints such as a next due date strictly after the actual day.

In Okkama, separate module files isolate the contract, consumer, provider,
and composition. In Java, separate compilation units in a single package
serve the analogous roles; the Java language need not use Java Platform
Module System modules for this. Each replay copies identical contract,
consumer and application sources for its language, then changes only
the provider file behind the same import/name. Sources and expected fixtures
are pinned in `SHA256SUMS`. This is source-level substitution with rebuild,
not live plugin loading or binary-compatibility evidence. The providers are
independently authored source files, not implementations by independently
recruited developers. There is no ownership, concurrency, isolation, identity,
equality, performance, or side-effect guarantee implied.

| Control | Exact observation in both implementations |
| --- | --- |
| Two-attempt policy | On day 30, ordinal 1 → 31; ordinal 2 and 3 → exhausted. |
| Three-attempt policy | On day 30, ordinal 1 → 31; ordinal 2 → 32; ordinal 3 → exhausted. |
| Public method but no declared nominal conformance | Okkama checker rejects `Billing.schedule(Provider, int, int)` and reports the required `RetryPolicy` signature; Java compiler rejects conversion of `Provider` to `RetryPolicy`. |
| Nominally valid but wrong behavior | The provider compiles, and gives 30 rather than 32 on ordinal 2. The behavior check detects the disagreement. |

Okkama JIT and interpreter each agreed byte-for-byte with Java in all three
executable controls (including the behavior-negative one). This is
**task-level parity**: explicit nominal role/interface bars a lookalike with
compatible method shape alone, but the type checker in neither arm proves
the selected retry policy honors the business rule. Using a structural
comparator would test a different contract and should be reported separately.
No conclusion about general maintainability or defect rates follows.

## Replay

On Linux x86-64, install the full official [Okkama 0.7.4 package](https://github.com/Okkama-lang/okkama/releases/tag/v0.7.4)
and Debian OpenJDK 21.0.13.1+2-1-deb13u1-Debian. The runner requires the
exact Okkama/Sparrow binary digests. The supplied Java compile launcher
uses the installed JDK compiler API, rather than relying on multi-file
source-launch (which JDK 21 does not provide).

```sh
./run.sh /path/to/okkama-0.7.4-linux-x86_64
```

We also replayed the existing [public Δ3 Okkama payment policy controls](https://github.com/Okkama-lang/okkama-research/tree/f5eeb506e7f8575cef9da70fc0e6d17c45798653/case-studies/payment/policy-delta3)
from the exact public revision above using the same Okkama package:

```sh
PATH=/path/to/okkama-0.7.4-linux-x86_64/bin:$PATH \
  sh case-studies/payment/policy-delta3/run-delta3.sh "$PWD"
```

All 24 runs (two arms, two engines, three fixtures, trace on/off) matched
their public expected results (15 + 11 + 11 underlying receipts, each
exercised eight times; no independent-sample inference). Trace receipts
and outputs were also checked by the existing runner. This new small probe
does not close any requirement for a broader, realistic independently
implemented provider crossover in the full billing system.
