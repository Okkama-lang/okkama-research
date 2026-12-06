# R12 Scala 3 comparator: public policy-substitution calibration

This extends the public Scala G01 implementation at
`Okkama-lang/okkama-research@34ec59372bd73ca0efed04d3fbe66b640bf0d3c4`.
It is an independent ordinary Scala 3 implementation of the neutral contract.
Inputs are public and previously validated; no private evaluator inputs,
scoring, timing, production durability or concurrency claim. No source was
published by this task.

## Design

- Keep the original Scala shape: immutable ledger and receipt maps, immutable
  event vector, enum mutations and payment states, typed `Either` for domain
  errors, and a fold of validated JSONL inputs. Add separate ADT variants
  for partial capture, partial refund and full refund, storing only the
  amounts that make sense for that state. Sort events by (timestamp, ASCII key).
- `CaptureMode.FullOnly` keeps the public baseline’s partial refusal.
  `CaptureMode.Partial` introduces Δ1. A successful partial capture or
  refund has the correct operation kind in receipts and timeline even when
  its resulting summary state is partial. Expiry is available before
  capture only. The public baseline validator does not admit refund commands.
- The ordinary Scala `RefundPolicy` trait is one typed function
  `Long => Boolean` via SAM conversion. Domain code knows no policy
  names or limit values. `Composition` selects an injected allow-all or
  per-refund limit of 30 for a process. Both policy compositions use the same
  compiled adapter/domain; the only operational difference is that injected
  value (or its stderr tracing decorator in verification mode).
- The immutable idempotency map looks up the (payment, key) before dispatch.
  It records the typed write, including timestamp but excluding step, and
  caches both posting and refusal. Exact retries return the original result;
  conflicting retries return `key_conflict`. Neither re-enters the policy.
  Unknown payment, state eligibility, positive amount and remaining budget
  precede policy. Denial uses `policy_denied` and posts no event. The
  separate JVM spy test checks invocation count and amount with unsuccessful
  and successful replays, conflicts, missing/state/amount/remaining guards,
  observed totals and unchanged event count. Public fixtures are not
  supplied to this authored typed test.

## Run

Pinned on Linux x86_64: Scala CLI 1.10.1 bootstrapped JAR, Scala 3.3.7,
ujson 4.3.2 and Debian OpenJDK 21.0.13.1 (build 21.0.13.1+2-1-deb13u1).
The runner checks launcher/JDK binary and module image, source hashes and
expected build/runtime artifact identities. `PUBLIC.sha256` checks the
original shared comparator and fixtures extracted directly from Git.
`BUILD-DEPS.sha256` pins resolved Maven compiler/dependency JARs by cache
path and `RUNTIME.sha256` independently checks the selected runtime jars.

```bash
./run.sh /path/to/okkama-research /path/to/scala-cli-1.10.1.jar /path/to/new-results
(cd /path/to/new-results && sha256sum -c RECEIPTS.sha256)
```

Use a configured Maven Central route for first resolution. An optional
`SCALA_CLI_JVM_ARGS_FILE` takes one argument per line (e.g. approved
HTTPS proxy and truststore settings); it is applied only to the compiler
launcher, not to the candidate process. Once the dependencies are cached,
use `COURSIER_CACHE=/absolute/coursier/cache SCALA_OFFLINE=1` for the
same run with no Maven connection. Set `JDK21_JAVA` if PATH selects a
different Java. The runner compiles once, then runs the same classpath for
all fixture/policy cells and the standalone typed guard test.

| Public control | Rows per run | Observed traced policy amounts |
| --- | ---: | --- |
| G01, original full-capture contract | 16 | none |
| G02, Δ1 default regression | 15 | 100 |
| G03, AllowEligible | 11 | 31, 30 |
| G03, PerRefundLimit(30) | 11 | 31, 30 |

G03 fixtures generate byte-identical input. Both trace and production
runs validate against their own public golden and are byte-identical
within each scenario; policy choices differ as intended. Guarded, unknown,
and replay checks are empirical claims about supplied or authored controls,
not a proof over all input or a cross-language ranking.
