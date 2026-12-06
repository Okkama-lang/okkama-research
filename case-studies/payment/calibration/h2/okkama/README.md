# Okkama H2 | typed-source calibration

This is **unscored calibration**, not a preregistered or comparative-language
result. It checks mechanisms on one small typed model. The JSONL payment
pilot remains a separate dynamic integration check.

Two arm files retain the same nominal Payment type, immutable fields, public
observation cap, transition guards, error shape, and capture values. S stages
a successor with `is ^Payment`; A is an ordinary action constructing a fresh
Payment. Both run the **exact same caller and observer files**, without a
special compiler flag or lint-as-error. The starting authorized value is 100,
with event count 1. Capturing increments that value to 2 on the new snapshot.
Here `events` is a synthetic count stored in the immutable value, not an
external journal or proof about external publication.

| Case | What varied | S · successor | A · ordinary |
| --- | --- | --- | --- |
| H2-01 | Observe the old value after consuming capture result | Accepted/correct: current is captured, history remains authorized | Same |
| H2-02 | Bare discard instead of publishing to the same holder | Statically excluded by the successor-use rule at the call | Accepted/incorrect: current remains authorized, events=1 |
| H2-02 unrelated | Discard an ordinary read after a correct publication | Accepted/correct | Same |
| H2-03 | Observe the captured value in a typed audit sink, but publish `before` | Accepted/incorrect: audit captured, current authorized | Same |
| H2-03 explicit ignore | Bind the result as `let _`, publish prior value | Statically excluded: the parsed binding can leave scope without consumption | Accepted/incorrect: current authorized |
| H2-04 | Same amount and operation on the captured fixture | Dynamic rejection `invalid_state`; existing captured value and count 2 unchanged | Same |
| H2-05 | Request 101 vs 100 from the authorized fixture | Dynamic rejection `exceeds_remaining`; existing authorized value and count 1 unchanged | Same |
| H2-06 | Mark old snapshot current while independently auditing both | Accepted/incorrect: current authorized; audit still observes both snapshots | Same |

All paired valid controls worked. Across 14 caller variants × 2 arms there
were 26 successful checks, builds and bytecode checks, with matching
observations in both JIT and interpreter; the two targeted source checks
were rejected with exit 1, not executed. Exact checker stderr:

```text
cases/h2_02_bare.ok:9:5: semantic error: Successor action result must be used
cases/h2_03_explicit_ignore.ok:6:9: semantic error: Successor action result must be used; binding "_" can leave scope without consumption
```

The successor detects a missed use in these examples, but does not enforce
that a genuinely used result becomes the current snapshot. It also does not
make states separate nominal types; the transition guards here run
dynamically in both arms. No staged-before-throw, external storage, concurrency,
repository-version guard or ownership-taking arm was evaluated.

## Reproduce

Use the [official Okkama v0.7.4 release][release] (source [ff74aa0a][source]).
This validation used its verified Linux x86_64 tarball, SHA-256
`b1d3fcaadaf85dc36bd73bc78ff39e679734f57b3088e0902baf8ad4324150c2`.
Put the matching `okkama` and `sparrow` binaries on PATH, then:

```sh
okkama fmt --check common.ok arms/*.ok cases/*.ok
python3 run.py --out ./local-calibration
```

The runner checks valid controls before variants, builds bytecode for all
accepted cases, verifies it, and runs each on both engines. It records
unmodified streams and process statuses, exact arm/caller/observer SHA-256,
runtime versions, binary hashes and host in the new output directory. Its
expected diagnostic and stdout values reproduce these **already observed**
calibration cases; do not treat them as preregistered scoring criteria.

[release]: https://github.com/Okkama-lang/okkama/releases/tag/v0.7.4
[source]: https://github.com/Okkama-lang/okkama/commit/ff74aa0aaf2ef922e3928179ca26634ef4c72faf
