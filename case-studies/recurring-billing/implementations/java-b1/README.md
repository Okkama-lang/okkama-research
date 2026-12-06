# Recurring billing · Java B1 proration candidate

A conventional Java 21 candidate for the synthetic recurring-billing case, extending the Java B0 comparator. Both B0 (`b0`) and B1 (`b1`) can be run with the same CLI and explicit `single` collection. B2/B3 are not implemented. This is a separate work product; the earlier B0 sources were not changed.

The normative inputs were the public [domain contract](https://github.com/Okkama-lang/okkama-research/blob/9914c3c4e780d6a424d0347cbfbe4a10370e9b87/case-studies/recurring-billing/README.md) and [observable schema](https://github.com/Okkama-lang/okkama-research/blob/9914c3c4e780d6a424d0347cbfbe4a10370e9b87/case-studies/recurring-billing/schema.md) at commit `9914c3c4e780d6a424d0347cbfbe4a10370e9b87`. Source was frozen before reading or running the T1 family; `Billing.java` SHA-256 is `8ccdccfcaf061f7c9a06e20bbdb5db2ea2ddd2bfaa291c1b6b11343ee0607763`. The stage's shared fixtures were then used as public-development calibration only. No Python oracle source, Okkama candidate source, other comparator design, or private holdout was consulted.

## Running

Java compiler/runtime: Debian OpenJDK **21.0.13.1+2-1-deb13u1-Debian**, x86-64, standard Java 21 language features (no preview). Java's source-file launcher uses the compiler in the same JDK image; no separate `javac`, build daemon, or Maven invocation needed. Jackson core/databind are **2.20.2**, annotations **2.20**, pinned by `dependencies.sha256`. Use the locked Debian build, and if needed set `JAVA_BIN` to its absolute executable path.

Stage the three verified dependency JARs under `lib/` (or run `./fetch-deps` once). Execution is offline with these present; the launcher checks local hashes. Python 3.9+ is only for the test helpers; it is not an implementation or runtime dependency.

```sh
./run config.json < commands.jsonl > receipts.jsonl
python3 check.py       # inherited B0 independent controls, unsupported revision now b2
python3 check_b1.py    # independently authored B1 edge trace
python3 check.py path/to/fixture.json  # supplies config and inputs only; typed receipt comparison
python3 check.py path/to/t5-opening-replay.json b1  # unaffected-behavior probe
```

The config is one UTF-8 JSON object; stdin/stdout are UTF-8 JSON Lines. The adapter verifies the entire input before constructing the engine. Invalid ingress exits 2 and emits no receipts; business errors are typed output receipts. Output is deterministic and independent of locale, timezone, network, wall clock, and randomized map traversal. JSON object order is not semantically significant; array order is.

## Implementation boundary

- **Open-period representation:** `Period` owns its immutable ordered accrual segments and the last accepted switch day. A segment captures the effective plan and price. Opening-day switch replaces the initial zero-elapsed segment. An accepted interior B1 switch starts a new segment on the current day; earlier segments remain unchanged. B0 checks the opening-day restriction first. Rejected requests and exact replay do not consume a switch slot. A pending cancellation does not block a B1 switch.
- **Invoice issuance:** closure seals the elapsed period before renewal; every segment becomes a contiguous positive-length line with a `long` exact numerator. Sum exact numerators first, round once by `(sum + 15) / 30`, then store the sealed immutable invoice terms. Neither collection nor later cycles can change them.
- **Config:** accept B1 as well as B0; each still requires one price at day zero per plan and explicit `single`. Compared with B0, the transport's only change is admitting `revision=b1`; command, event, receipt, and read schemas are unchanged.
- **Unchanged:** replay key identity and typed operation equality, cached results/event snapshots, priority scheduler and cancellation ordering, collection behavior, and wire projection shapes. All changes to the implementation are in `Billing.java`, grouped in the existing domain, engine, and wire sections. There is no production integration or generic cross-stage abstraction introduced just to favor a comparison.

## Verified receipts

| Check | Result | Fixture SHA-256 (when external) |
| --- | --- | --- |
| B0 public T5 opening/replay (both native B0 and B1 override) | 12 / 12 each | `db9198ddb868cb1bcfb2763810513f10f33dfb3fffcc81fef5efe64228070917` |
| Public-development T1a B1 proration | 13 / 13 | `7ca70dd915cf12ac2ac46466582c93c7acbbd4e07b4850ecd44a50ea4d47d17a` |
| Public-development T1b B1 rounding trap | 7 / 7 | `9846973a99dae4deca36f466bd2de471b859ddacacc92e19a15934bcac563c99` |
| Public-development T1c B0 interior guard | 5 / 5 | `c07c8b1390127acfea82cb187ef0f443ee05e3022429d7c450299fd979621290` |
| Inherited independent B0 controls | PASS | not applicable |
| Independently authored B1 controls | 35 receipts, selected exact checks pass | not applicable |

Pinned T5 is `fixtures/t5-opening-replay.json` in the same public specification directory at the commit above. The T1 family is from the stage coordinator; fixture filenames are `t1a-b1-proration.json`, `t1b-b1-rounding-trap.json`, `t1c-b0-interior-guard.json`. All calibration matched on the frozen source, with no correction based on fixtures. Comparison verifies exact types and keys, receipt order, and ordered nested arrays. The independent B1 edge trace checks exact half, just below half, sum-before-rounding, 29 days at upper-bound price, opening replacement, pending cancellation, error precedence, retries vs fresh switches, and sealed history across collection and later closure. No private, fully exhaustive, timing, scoring, or language-superiority claim is made.
