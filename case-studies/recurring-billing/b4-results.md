# B4 engineering slice: deferred plan changes

Exploratory comparison, not held-out evidence. [Frozen requirement](b4-scheduled-switch.md);
parent sources: [Java B3](implementations/java-b3) and [Okkama B3](implementations/okkama-b3).
Their files were not changed.

## Behavior

Five neutral traces produced 57 matched B4 receipts in Java 21 and Okkama 0.7.4
(Sparrow JIT and interpreter). Eight no-schedule receipts also matched the
paired B3 control. The existing 13 B0–B3 public traces (143 receipts) still
passed on both implementations; both Okkama engine outputs agreed.
The neutral oracle passes 15 unit tests. It rejects the B3 schedule trace
before output; Java also rejects it before output. Okkama's streaming
adapter relies on validated public inputs; launch it behind shared ingress
if whole-trace malformed-input rejection is required.

## What changed

Java stores the deferred plan in the existing Active record. Okkama stores it
in Subscription and exposes it to renewal through a named cap; a successor
records the new schedule. Both leave the invoice calculation, retry policy,
price catalog, and externally returned subscription shape unchanged. Both
introduce a new command and event, necessarily extending the wire contract;
Okkama also adds a cap and action to the internal domain API. Java touches one
candidate source file; Okkama touches four. This counts their existing file
boundaries, not semantic modules or engineering effort.

Exploratory lexical deltas (B3 → B4, excluding tests/build files):
Java domain plus orchestration 3,939 → 4,205, wire plus entry 1,525 → 1,594.
Okkama domain plus orchestration 3,564 → 3,899, wire plus entry 2,189 → 2,291;
unchanged catalog and collection modules excluded. Tokens were counted per
file using the existing G01 Okkama/Java scanner, counting separators and
keeping string literals intact, with comments and whitespace excluded. The
Java split is the beginning of its nested Wire class. These are mixed
domain/orchestration counts, not a strict domain subtotal; neither TOK nor
file count measures cognitive load or maintainability. No runtime benchmarks
or human studies were run. Go/Scala B4 are outside this initial result.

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
