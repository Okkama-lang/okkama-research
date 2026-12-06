# Recurring billing · independently derived Java baseline (B0)

This is a conventional Java 21 comparator for the synthetic recurring-billing case, not an external validation, protocol server, payment system, performance result, or a claim about superiority of a language. Scope is **B0 / single** only. The implementation and local controls were written from the public [domain contract](https://github.com/Okkama-lang/okkama-research/blob/9914c3c4e780d6a424d0347cbfbe4a10370e9b87/case-studies/recurring-billing/README.md) and [observable schema](https://github.com/Okkama-lang/okkama-research/blob/9914c3c4e780d6a424d0347cbfbe4a10370e9b87/case-studies/recurring-billing/schema.md) at commit `9914c3c4e780d6a424d0347cbfbe4a10370e9b87`. The public T5 was fetched after implementation and control authorship as calibration only. No Python oracle source, Okkama candidate, other comparison implementation, or private holdout was consulted.

## Running

Toolchain used and locked by the launcher: Debian OpenJDK **21.0.13.1+2-1-deb13u1-Debian**, x86-64, standard Java 21 language features (no preview). The Java source-file launcher uses the compiler in the same JDK image; no separate `javac`, build daemon, or Maven invocation is required. Jackson core/databind are **2.20.2**, annotations **2.20**; Maven Central artifact hashes are in `dependencies.sha256`. For exactly reproducible setup use the locked Debian build, and if needed set `JAVA_BIN` to its absolute executable path.

Stage the three verified dependency JARs under `lib/` (or run `./fetch-deps` once). Execution is offline with these present; the launcher checks the local hashes. Python 3.9+ is only a validation convenience; it is not an implementation or runtime dependency.

```sh
./run config.json < commands.jsonl > receipts.jsonl
python3 check.py
```

The config is one UTF-8 JSON object; stdin/stdout are UTF-8 JSON Lines. The adapter parses and verifies the entire input before constructing the engine. Invalid ingress exits 2 and emits no receipts. Business errors remain ordinary typed receipts. Output is deterministic and independent of locale, timezone, network, wall clock, and randomized map traversal. JSON object order is not semantically significant; array order is.

To validate against the same public sample (this optional fetch is separate from billing execution):

```sh
curl -fsSL 'https://raw.githubusercontent.com/Okkama-lang/okkama-research/9914c3c4e780d6a424d0347cbfbe4a10370e9b87/case-studies/recurring-billing/fixtures/t5-opening-replay.json' -o /tmp/billing-t5.json
echo 'db9198ddb868cb1bcfb2763810513f10f33dfb3fffcc81fef5efe64228070917  /tmp/billing-t5.json' | sha256sum -c
python3 check.py /tmp/billing-t5.json
```

## Shape and evidence

Typed command records are the equality-bearing replay payloads. A sealed service model and immutable records represent subscriptions and sealed invoice terms. Collection state is separate from invoice terms. Projection records are immutable snapshots, not views over mutable repositories; cached receipts therefore keep the original snapshots and events. Mutable maps and a priority queue are private indexes in one sequential engine. The scheduler sorts by actual day then ID, and the per-subscription invoice map sorts by cycle start. Arithmetic is integer `long`, including the unrounded numerator.

The local controls cover cancellation vs horizon precedence, canceled trials, cancellation clearing, error precedence, attempt success and exhaustion, late collection, exact cached failures and receipts, payload conflicts, identity scoping, opening-day switch slots, upper-bound arithmetic, ordering across subscriptions, jump-vs-split advancement, and malformed-ingress rejection with no partial output. Some checks are exact expected projections; others are metamorphic, not proofs. The public calibration matched all **12** ordered receipts with recursive JSON type checks, exact object keys, and ordered arrays. There is no claim of held-out, full conformance, empirical effort, or B1/B2/B3 coverage.

In B0, every configured plan is available from day 0; a collectible invoice has never been attempted because the one eligible attempt always makes it terminal. Thus `plan_not_yet_available`, `not_due` and `already_attempted_today` are unreachable on legal fresh B0 inputs (the not-due guard is retained; the per-day slot for attempts is represented by B0 terminal state). Validation is intentionally narrow. No B1–B3 implementation or policy substitution measurement is claimed.
