# Recurring billing · Java B2 collection policy candidate

A conventional Java 21 candidate for the synthetic recurring-billing case, extending the Java B1 comparator in a separate directory. The explicit configurations `b0/single`, `b1/single`, `b2/retry3`, and `b2/retry2` share one CLI. B3 and live payment integrations are not implemented. Prior Java B0/B1 trees were not changed.

Normative inputs: [domain contract](https://github.com/Okkama-lang/okkama-research/blob/9914c3c4e780d6a424d0347cbfbe4a10370e9b87/case-studies/recurring-billing/README.md) and [observable schema](https://github.com/Okkama-lang/okkama-research/blob/9914c3c4e780d6a424d0347cbfbe4a10370e9b87/case-studies/recurring-billing/schema.md) at commit `9914c3c4e780d6a424d0347cbfbe4a10370e9b87`. `Billing.java` SHA-256 `cf0650a70fd2fb3a0bc420e8f9764a6932dbfd8792fead8bce819254a8586590` was frozen before shared T2 fixtures were accessed and was not changed after consulting them. Shared fixtures are public-development calibration only. No Python oracle source, Okkama candidate source, other comparator design, or private holdout was consulted.

## Running

Java compiler/runtime: Debian OpenJDK **21.0.13.1+2-1-deb13u1-Debian**, x86-64, standard Java 21 language features (no preview). The Java source-file launcher uses the compiler in the same JDK image; there is no separate runtime build daemon or Maven invocation. Jackson core/databind are **2.20.2**, annotations **2.20**, pinned in `dependencies.sha256`. Use the locked Debian build, and if needed set `JAVA_BIN` to its absolute executable path.

Stage the three verified dependency JARs under `lib/` (or run `./fetch-deps` once). Execution is offline with these present; the launcher checks local hashes. Python 3.9+ is only for test helpers; it is not a runtime dependency.

```sh
./run config.json < commands.jsonl > receipts.jsonl
python3 check.py       # inherited B0 independent controls
python3 check_b1.py    # inherited B1 independent controls
python3 check_b2.py    # independent B2 positive/negative CLI controls
./check_policy         # compiles a test-only typed policy spy and checks invocation behavior
python3 capture.py new-output-dir /path/to/fixture1.json /path/to/fixture2.json
```

The config is one UTF-8 JSON object; stdin/stdout are UTF-8 JSON Lines. The adapter verifies the entire input before constructing the engine. Invalid ingress exits 2 and emits no receipts; business errors are typed output receipts. JSON object order is not semantically significant; array order is. `capture.py` runs each input sequentially and preserves serialized input, actual stdout/stderr, exit status, fixture/source digests, and exact typed comparison status; stdout is not filtered.

## Changed areas and substitution boundary

- **Policy and composition:** `RetryPolicy` is an ordinary Java functional interface over ordinal and actual attempt day, returning a sealed exhausted-or-next-due choice. The transport validates revision/preset pairs, then the entry point selects the function once and passes it into the engine constructor. Runtime dispatch through one typed parameter is the same for both presets; there are no engine branches over preset identity and no consumer API changes between Retry3 and Retry2. The two policy functions are co-located in the preset registry; changing config is sufficient to substitute.
- **Collection engine:** the engine retains terminal/due/same-day precedence, invocation gating, ordinal assignment, recording, and enforcement of strictly later bounded days. Call the policy only on fresh eligible failures, including final allowed ordinals and invalid proposals; rejected commands, exact replay, success and time advance do not call it. Success always pays; an exhausted decision or invalid proposal exhausts.
- **Projection:** immutable per-invoice attempt history tracks ordinal, actual day, decision, and that attempt's own next due. Collection state is separate from unchanged sealed invoice terms. Updating collection replaces the invoice record with the same terms, so cached receipts retain historical views and later retries cannot reprice. `PolicySpy.java` uses production typed construction and write entry points without modifying the engine.
- **Unchanged:** command/envelope tags and shapes, ID and fingerprint equality, error codes, scheduler, subscription updates, price calculation, B0 and B1 proration rules, and stored invoice terms. There is no throughput, comprehension, maintainability, or language-superiority inference here.

## Evidence and limits

| Fixture | Expected receipts | SHA-256 |
| --- | ---: | --- |
| T5 B0 | 12 | `db9198ddb868cb1bcfb2763810513f10f33dfb3fffcc81fef5efe64228070917` |
| T1a B1 proration | 13 | `7ca70dd915cf12ac2ac46466582c93c7acbbd4e07b4850ecd44a50ea4d47d17a` |
| T1b B1 rounding | 7 | `9846973a99dae4deca36f466bd2de471b859ddacacc92e19a15934bcac563c99` |
| T1c B0 guard | 5 | `c07c8b1390127acfea82cb187ef0f443ee05e3022429d7c450299fd979621290` |
| T2a late, Retry2 | 14 | `9c352c3abe358af972ea5603985de82344c6fb781e9fd69883c31136a7ec4c07` |
| T2a late, Retry3 | 14 | `bedff9fc0507e6b868a1a6559f168291df3063b2de03d703196a04fb2652cc05` |
| T2b early then paid, Retry2 | 8 | `3238b3ed732dc5c18c7b8b2124b7c1e76582e6a712e12bb0653cf5ec8dea9ccd` |
| T2b early then paid, Retry3 | 8 | `5c170fd795ed0c7641427eb7ab50e8fe415604b0ea0ca67337655305619ffa0a` |
| T2c third failure, Retry3 | 10 | `0ee6297647cf3fc7aac8f89eaf7ae750104cc27ecd7ed228e5ee19a5c90efc3f` |
| T2d horizon, Retry3 | 8 | `2977d33ee9d2015e3ae9c8f5bd6278eadcfbfe48d3c0920b5f62bfc3a29e1814` |

First comparison batch: T5 and T1a matched. T1b run exited 0 but stdout had a line that failed JSON parsing (column 7); the original check helper did not retain the offending bytes. Cause and semantic outcome for that run are unknown. That batch stopped there. A subsequent complete batch on the unchanged frozen source matched all 99 receipts. See the separate exact-capture rerun under `captures-rerun/` when available. The capture directory is ignored in source version control; its 50 files are enumerated in `captures-rerun.sha256`. Regenerate captures against the fixture digests above, or verify retained captures with `sha256sum -c captures-rerun.sha256`.

Independent B2 CLI tests check 40 receipts across both presets and five malformed configuration cases; the typed spy verifies exact invocation ordinals/days, never calling on rejected outcomes/replays/success/advance, and rejects same-day or out-of-range schedule proposals. A first accepted attempt always either schedules a strictly later day or makes the invoice terminal, so the defensive same-day slot is never the first applicable error on a legal B2 trace. All results are development evidence, not exhaustive conformance or held-out results.
