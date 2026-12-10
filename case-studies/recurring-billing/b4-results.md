# B4 engineering slice: deferred plan changes

Exploratory comparison, not held-out evidence. [Frozen requirement](b4-scheduled-switch.md);
parent sources: [Java B3](implementations/java-b3), [Okkama B3](implementations/okkama-b3),
[Go B3](implementations/go-b3), and [Scala B3](implementations/scala-b3).
Their files were not changed. The new Go and Scala baselines were separately
published at `592be40` and `99da9aa` before either was adapted.

## Behavior

Five neutral traces produced 57 matched B4 receipts in Java 21, Okkama 0.7.4
(Sparrow JIT and interpreter), Go 1.26.1, and Scala 3.3.7. Eight no-schedule receipts also matched the
paired B3 control. The existing 13 B0–B3 public traces (143 receipts) still
passed in all four implementations; both Okkama engine outputs agreed.
The neutral oracle passes 15 unit tests. It rejects the B3 schedule trace
before output; Java also rejects it before output. Okkama's streaming
adapter relies on validated public inputs; launch it behind shared ingress
if whole-trace malformed-input rejection is required.

## What changed

| Candidate | Where deferred state and validation live | Existing source files touched |
|---|---|---|
| Okkama | [Subscription cap and successor](implementations/okkama-b4/domain.ok#L113); [ledger validates and consumes](implementations/okkama-b4/ledger.ok#L260). | 4: domain, ledger, main, wire |
| Java | State belongs to [Active](implementations/java-b4/Billing.java#L85); [engine validates and consumes](implementations/java-b4/Billing.java#L355). | 1: Billing (contains model, engine, and wire) |
| Go | [Private account field](implementations/go-b4/billing.go#L111); [engine validates and consumes](implementations/go-b4/billing.go#L313). Empty string is safe for absence because the contract forbids empty plan identifiers. | 2: billing, main |
| Scala | State belongs to [Service.Active](implementations/scala-b4/Domain.scala); [billing engine validates and consumes](implementations/scala-b4/Billing.scala). | 3: Domain, Billing, Main |

All four leave invoice arithmetic, retry policy, price catalog, and subscription
snapshot shape unchanged. The new command and event extend the wire contract
in all four. Okkama also adds a named cap and action to the domain API. Java and
Scala confine the optional pending plan to the active variant in their models;
Okkama and Go clear it at renewal or end. File counts reflect how each existing
candidate was split, not how much effort it took or how many rules changed.

A temporary Go business-rule variant selecting the price on the advance target
rather than the renewal boundary failed the public boundary replay: it selected
the day-62 price (1,200) in place of day 60 (900), while the old invoice remained
300. This checks that the shared fixture distinguishes the two rules; it is
not a claim that one language statically prevents the mistake.

Exploratory lexical deltas (B3 → B4, excluding tests/build files):
Java domain plus orchestration 3,939 → 4,205, wire plus entry 1,525 → 1,594.
Okkama domain plus orchestration 3,564 → 3,899, wire plus entry 2,189 → 2,291;
unchanged catalog and collection modules excluded. Tokens were counted per
file using the existing G01 Okkama/Java scanner ([recount and raw data](../../tooling/recurring-billing-b4)), counting separators and
keeping string literals intact, with comments and whitespace excluded. The
Java split is the beginning of its nested Wire class. These are mixed
domain/orchestration counts, not a strict domain subtotal; neither token nor
file count measures cognitive load or maintainability. No runtime benchmarks
or human studies were run. Token results are limited to Okkama and Java; Go and Scala are included in the behavioral and structural comparison.

## Reproduce

From the repository root:
```sh
b=case-studies/recurring-billing
(cd "$b/oracle" && python3 -B -m unittest -v)
"$b/implementations/java-b4/fetch-deps"
python3 "$b/implementations/java-b4/check_b4.py" "$b/fixtures/b4"
python3 "$b/implementations/okkama-b4/check_b4.py" "$b/fixtures/b4" "$b/oracle/oracle.py"
```
The Java runner pins Debian OpenJDK 21.0.13.1 and the exact Jackson jars.
Use same-package official Okkama and Sparrow 0.7.4; binary pins and older
control reproduction instructions are in [Okkama B3](implementations/okkama-b3#reproduce).

For the other arms see the [Go instructions](implementations/go-b4) and the [Scala instructions](implementations/scala-b4).
