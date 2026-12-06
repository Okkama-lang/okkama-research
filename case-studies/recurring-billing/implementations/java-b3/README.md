# Recurring billing · Java B3 historical pricing candidate

Conventional Java 21 implementation of the synthetic recurring-billing case, extending the frozen Java B2 comparator in a separate directory. Accepts explicit `b0/single`, `b1/single`, `b2/retry2`, `b2/retry3`, `b3/retry2` and `b3/retry3`. There are no live payments, real account data, concurrent operations, or integrations.

The implementation and independent controls were derived from the [neutral domain specification](https://github.com/Okkama-lang/okkama-research/blob/9914c3c4e780d6a424d0347cbfbe4a10370e9b87/case-studies/recurring-billing/README.md) and [observable schema](https://github.com/Okkama-lang/okkama-research/blob/9914c3c4e780d6a424d0347cbfbe4a10370e9b87/case-studies/recurring-billing/schema.md) at commit `9914c3c4e780d6a424d0347cbfbe4a10370e9b87`. Parent Java B2 `Billing.java` SHA-256: `cf0650a70fd2fb3a0bc420e8f9764a6932dbfd8792fead8bce819254a8586590`. B3 `Billing.java` was frozen before accessing shared B3 vectors, SHA-256 `d9374984afabc629fcecc21a57ae05d5eb4674871aa76150848908fd0416c5d4`. No Okkama candidate or Python oracle source, other comparator design, or private holdout was consulted.

## Running

Locked runtime and source-file compiler: Debian OpenJDK **21.0.13.1+2-1-deb13u1-Debian**, x86-64, standard Java 21 (no preview). Jackson core/databind are **2.20.2**, annotations **2.20**; exact artifact hashes are in `dependencies.sha256`. Use the locked Debian build, and if needed set `JAVA_BIN` to its absolute executable path.

Stage the three verified dependency JARs under `lib/` (or run `./fetch-deps` once). Execution is offline once dependencies are staged. Python 3.9+ only drives tests, not the Java candidate. The config file is one UTF-8 JSON object; stdin/stdout are UTF-8 JSON Lines. Malformed input exits 2 and produces no receipts; business errors are typed output.

```sh
./run config.json < commands.jsonl > receipts.jsonl
python3 check.py       # inherited B0 independent controls
python3 check_b1.py
python3 check_b2.py
./check_policy         # typed retry spy and non-monotone catalog probe
python3 check_b3.py    # independently authored catalog controls
python3 capture.py new-capture-dir /path/to/fixture1.json /path/to/fixture2.json
```

The capture script writes the actual per-trace config/input, stdout/stderr, exit status, fixture/source digests, and exact typed comparison status. It does not filter stdout or coerce field types. No calibration result is held-out evidence, a measure of authorship effort, a performance claim, or a full conformance proof.

## Changed areas

- **Catalog:** each plan owns a sorted immutable map of effective day to immutable price (version ID, integer unit price). Selection uses floor-by-day, not version-name ranking; lookup has no monotonic cursor. B0–B2 retain exactly one day-zero version. B3 permits a first version in the future; wire ingress rejects empty, duplicate, unordered, out-of-range, or wrongly typed catalog data.
- **Service:** start distinguishes an absent plan from one without an effective version before validating the horizon. Trial creation checks availability without capturing a quote; conversion selects at its actual boundary. Opening an active paid period snapshots the price selected on that boundary, even during a jump. Switching selects at the current day after earlier state/day/slot guards and before same-plan rejection.
- **Sealing/replay:** existing immutable B1 accrual segments and B2 invoice terms, receipt snapshots, history and policy boundary are unchanged. A new catalog version doesn't mutate an open segment, a sealed invoice, or a cached receipt. Invoice pricing uses each stored segment's version and amount, even when a plan is left and later revisited.
- **Scope:** production edits are catalog/domain records, config ingress, and three price-selection boundaries in `Billing.java`; no new wire field or output type. `PolicySpy.java` was adapted only at typed test catalog construction; the production retry interface and spy assertions were not changed.

## Verification

Captured public-development B3: **44 exact ordered typed receipts across three fixtures**, with exit 0 and empty stderr on all three. No change to frozen production source was needed after the first comparison.

| Shared fixture | Receipts | Fixture SHA-256 |
| --- | ---: | --- |
| `t3-sealed-pricing.json` | 21 | `d8537d63f94fbb1d640fac133874bd4f7fd200a0385328d4ddeaa1462f0f5116` |
| `t6a-trial-effective-boundary.json` | 9 | `d3652314be44d9863202b114836c5f79baeb4a89b9bf50bd6d12e122fd68da4b` |
| `t6b-switch-effective-boundary.json` | 14 | `721e953a31f63f6e04b4ff0cd3654157524eab412b45fa4244138fc35ecfe088` |

Captured regressions: **99 exact ordered typed receipts across ten fixtures** (12 T5 B0, 25 T1 B0/B1, 62 T2 B2). All exited 0 with empty stderr. `captures-b3/` and `captures-regression/` preserve actual I/O and metadata; `sha256sum -c captures.sha256` verifies all captures.

Independent B3 tests passed **40 receipts and nine malformed catalog/config probes**, including boundary-selected versions while jumping, late collection of old terms, replay of success and business rejection after a catalog step, no same-plan repricing, and horizon-vs-availability precedence. The typed catalog probe also passed non-monotone lookups in both directions and tested defensive copying/immutability. The typed retry spy passed without a production retry-policy change.

Inherited independent B0 boundary/replay/jump/ingress, B1 (35 receipts), and B2 (40 receipts plus malformed config) suites also passed in the B3 tree.
