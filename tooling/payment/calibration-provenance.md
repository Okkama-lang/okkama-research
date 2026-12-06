# Payment pilot: calibration provenance and pre-score gate

Status: **calibration**, not a preregistration or a comparative result.
Contract: [payment evolution pilot](../../methodology/payment-evolution-pilot.md).
The G01–G03 expected traces are public development controls and must never be scored.

## Toolchain lock

The reproducible run has two separate locks: source (commits, fixture and adapter digests)
and execution (exact observed binaries, dependency locks and flags). An empty value is
a blocker, not permission to silently use the latest version.

| Arm | Calibration choice | Evidence required to enter the scored matrix |
| --- | --- | --- |
| Okkama | Official v0.7.4; Sparrow interpreter and JIT as separate cells | Exact release commit, installer/archive and executable SHA-256, runtime mode and flags |
| Java | ECJ 3.39.0 targeting 21, OpenJDK 21.0.13.1 (Debian), no preview | Exact compiler and Java runtime vendor/build, JDK archive hash and locked JSON dependencies |
| Rust | Rust 1.89.0, Rust 2024 edition | Exact rustc/cargo versions, target, toolchain archive hash, Cargo.lock and build profile |
| Scala | Scala 3.3.7 LTS / Scala CLI 1.10.1; same JDK line as Java | Exact compiler/runner versions, JDK build, complete resolved dependency hashes and JVM flags |
| Go | Official Go 1.25.0; standard library for transport | Exact go version, compiler archive hash, GOOS/GOARCH/CGO_ENABLED; GOTOOLCHAIN=local |
| Oracle | CPython 3.12.16 on initial Debian 13 x86-64 calibration | Exact executable/host image and reference/comparator source digests |

Record build commands and runtime versions separately. A JRE version is not proof
of a matching JDK. No timing is used while qualifying the matrix. Each candidate
is a fresh local process receiving the same extracted input bytes, not the expected
fixture. Record actual exit status, parsed comparison and raw streams. Keep
failed, timed-out and unavailable cells; don't convert them to a pass or drop them.
For the scored run also record CPU, kernel, OS image digest, memory, scheduling,
frequency/power controls, warmup and process model. Keep the toolchain record
with the run, not only in developer setup instructions.

## What the pilot is meant to tell us

The primary result is a pair of engineering observations: which mistakes stop
at the compiler and which unchanged clients survive a change in representation.
Publish side-by-side before/after source for each matched case, point to the exact
decision boundary and report failures and parity. Also show edit propagation when
requirements change; count affected modules and contracts, not only lines. Code
readability judgments in the report are reviewer observations, not measured
effects on comprehension unless a separate developer study supports them.
Runtime is secondary: estimate the cost of the same guarantees only after behavior
and work are equivalent. Do not rank the languages by throughput or combine the
endpoints into a single winner score.

## Decision procedure before any scored claim

1. Build idiomatic command adapters independently. Require clean builds and matching
   G01 behavior before starting Δ1/Δ2/Δ3 on a candidate. G02 and G03 also remain
   calibration. A passing calibration run is an integration check only.
2. Freeze the exact baseline revisions and unchanged summary/timeline consumer
   sources. Keep the two Okkama pairs separate: successor vs immutable action
   holds the observation interface fixed; cap vs ordinary read-only projection
   holds the transition implementation fixed.
3. Independently author and lock disjoint score fixtures and the typed-source test
   manifest before scored execution. Store fixture IDs and SHA-256; agree valid
   controls and diagnostic families without tuning them to favored outcomes.
   Compare each incorrect case only if its valid control works.
4. For H2, record one of: statically excluded for the intended reason; dynamically
   rejected before a write; accepted and correct; accepted and incorrect; or
   invalid/unmeasured. If an arm merely reports a lint, label it separately. The
   primary paired outcome is a move to justified static exclusion; report parity
   and reverse cases instead of discarding them.
5. For H3, require the unmodified typed consumers to build and the old behavioral
   oracle to pass after Δ2. Record edits to those predeclared modules and exact
   API deltas. Count two unchanged compatible arms as parity. A compile failure
   or changed output is not zero edits. Report composition-root edits separately.
6. Obtain idiom and methodology review. Lock the test matrix, exact toolchain
   and analysis in a public commit before the first scored run, then record
   deviations. Performance needs its own locked protocol; this runner deliberately
   has no timing endpoint. No scoring is permitted while a lock entry is missing.

## Local calibration runner

Run a built adapter, not its compiler; check its version separately. The command
after `--` is executed as an argument vector, not a shell string. Run only trusted
local research adapters. Output goes to a new directory so prior runs are not
overwritten. Keep real credentials and personal information out of commands and
output before publishing artifacts.

```sh
python3 tooling/payment/run_calibration.py --case g01 \
  --out /tmp/okkama-research-g01-example --candidate my-adapter \
  --toolchain 'vendor and exact version from build/runtime' -- ./build/payment-adapter
```

The runner records `input.jsonl`, `stdout.jsonl`, `stderr.txt`, `comparison.txt`
and `run.json`. Use a new directory for each attempt. Set stage/policy in the
adapter command when switching cases; the runner selects the matching comparator
fixture and flags but does not guess candidate-specific arguments.
