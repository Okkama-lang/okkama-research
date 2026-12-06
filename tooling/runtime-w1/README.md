# W1 fixture generator and correctness preflight

**Public development tooling.** Generates deterministic interleaved JSONL
payments using the public G01 baseline contract, not G02/G03 or a private
case. It has no timers, no services, and no benchmark result. A simple batch
wrapper can use its files later only after all compared adapters satisfy
the same contract and a separate timing protocol is frozen.

Each four-account group covers one captured, expired, declined and
left-authorized payment. Profiles rotate by seed and interleave requests
across accounts without changing per-account order. The generator uses a
specified SHA-256 seed mapping rather than ambient RNG state, emits exact
canonical expected receipts from handwritten small scenario scripts, and
adds final per-account summary and timeline reads plus a global summaries
read. It includes a late rejected retry that stays rejected after account
creation, a successful retry after state changed, repeated keys with changed
payload, state/amount errors, an out-of-order event timestamp, and a tied
timestamp sorted by ASCII event key. Only the result and count of each unique
fresh accepted write are used as posts; replay receipts do not count as posts.

The independent public `payment_oracle.py` compares bounded generated samples
against replay rules and state transitions; this generator does **not** ask
it to author the expected outputs. The oracle's invariant scan after each
request is quadratic at scale, so keep that particular cross-check small.
Production-sized generator/verifier use one account-ordering pass and stream
rows, except that a complete global summaries array is an intentional
observation. Bounds are uint64 seed and 4–50,000 accounts; start small for
correctness and lock any later workload size before measurements.

## Run the correctness check

Use Python 3.11+ (validated on 3.12.16). From the root of the research
repository, with this folder installed at `tooling/runtime-w1`:

```sh
set -eu
tmp=$(mktemp -d)
py=tooling/runtime-w1/w1.py
public=tooling/payment
python3 -m unittest discover -s tooling/runtime-w1
python3 "$py" generate --seed 23 --accounts 64 --out "$tmp/fixture"
python3 "$public/payment_oracle.py" "$tmp/fixture/input.jsonl" > "$tmp/reference.out"
python3 "$py" verify --fixture "$tmp/fixture" --actual "$tmp/reference.out" \
  --candidate-exit 0 --tooling "$public"

# Substitute a separately built G01 adapter, preserving its actual status.
status=0
/path/to/compiled-adapter < "$tmp/fixture/input.jsonl" > "$tmp/candidate.out" \
  2> "$tmp/candidate.stderr" || status=$?
python3 "$py" verify --fixture "$tmp/fixture" --actual "$tmp/candidate.out" \
  --candidate-exit "$status" --tooling "$public"
```

For Okkama build the public `implementations/okkama/{main,ledger,wire}.ok`
with `okkama build` then `sparrow check` the SPB and use
`SPARROW_CORE_INTERPRET=0 sparrow run ./path.spb` (JIT) or
`SPARROW_CORE_INTERPRET=1 sparrow run ./path.spb` (interpreter) in place of
`/path/to/compiled-adapter`. For Java use the separately built Java
adapter, with its pinned ECJ/Jackson hashes and documented launcher.

`manifest.json` records exact input/expected/generator byte digests, seed,
mode, operation mix, read ratio among all commands and exact-retry ratio
among writes (each recorded as an integer pair), expected unique posts,
and payment count. The verifier regenerates the seed-derived rows, validates
schema and receipt order, compares typed values, preserves timeline order,
normalizes only unordered summaries, and checks actual end-state membership and
unique posted history against expected effects. Source-dependent digest checks
intentionally require the exact generator; a changed generator needs a new
fixture. The verifier emits raw and canonical stdout hashes and the exact
shared comparator hash. That is a correctness gate, not evidence that an
optimized implementation internally performed a particular CPU instruction or
allocation. Keep raw stdout/stderr separately.

## Observed preflight

Seed 23, 64 accounts: 483 commands, 336 writes, 147 reads, 80 exact replays
(32 accepted/48 rejected outcomes), 16 key conflicts, 96 unique posts and
64 final payment summaries. The independent Python oracle and separately
built Okkama v0.7.4 JIT and interpreter and Java 21 (ECJ 3.39.0/Jackson 2.18.3)
produced the same canonical output SHA-256
`989a6861d665ad665f318734b6c270374bbb1afd2b878a3e345fc6f25ee5f4f3`.
Input SHA-256
`c68f63ada18059d8f6ba4b9465c9b42bbf349ef2492cc9b1ea7cd79b5485780f`.
The original G01 fixture is unchanged. Go and Rust were not run on this
generated trace because their pinned toolchains were not present in the
current executor. Do not infer cross-language compatibility beyond the
verified candidates. No timings, intervals, or rankings were generated.
