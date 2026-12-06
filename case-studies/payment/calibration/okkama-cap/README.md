# Okkama / caps: Δ2 calibration

The before arm stores authorized and captured totals. The after arm derives
them from immutable journal entries and keeps status and the replay index.
The baseline can post one authorization decision and at most one terminal
movement (a full capture or expiry); the after arm uses that bound rather than
scanning the whole journal. That representation is for the G01 contract, not
partial-capture Δ1. The private successor and public observations are retained
in both arms. No scored H3 evidence or performance claims.

Only `ledger.ok` changes. In both arms `main.ok` reads summary/timeline and
`wire.ok` serializes their observational types. Both are byte-identical across
the change. Their SHA-256 digests:

- `main.ok`: `38e75c512265873b0fd77e6520e846357b49b30789b1fb47f9a0b4d3fef61be9`
- `wire.ok`: `2bfcb6e42b1dfdd74c90f9208fe925f01210a533407ecb8e1789eda54a9fc6e0`

For each of the four arm × engine combinations: format, source check,
bytecode build and bytecode check passed; exit 0, no stderr, and all 16
G01 responses matched. The four raw stdout streams were byte-identical:
`cc0c391bb9b888ca9c5cdb971bf68e23f96da67e06e2b5d58cdfb0a776124e8e`.
An additional unscored differential trace of 2,818 responses was also
byte-identical across all four combinations. The baseline trace was previously
cross-checked against the independent Python oracle.

## Reproduce from the baseline checkout and patch

Keep the original baseline sources intact. Use official Okkama and Sparrow
0.7.4 from the same package as described in the baseline README. From Bash,
set `repo` to an absolute path of the research checkout containing the baseline
and `delta` to the absolute path of `okkama-delta2.patch`. Then:

```bash
set -euo pipefail
tmp=$(mktemp -d)
mkdir "$tmp/before" "$tmp/after"
for name in main ledger wire; do
    cp "$repo/implementations/okkama/$name.ok" "$tmp/before/"
    cp "$tmp/before/$name.ok" "$tmp/after/"
done
patch -d "$tmp/after" -p3 < "$delta"
for name in main wire; do
    cmp "$tmp/before/$name.ok" "$tmp/after/$name.ok"
    sha256sum "$tmp/before/$name.ok" "$tmp/after/$name.ok"
done
test "$(okkama --version)" = "okkama 0.7.4"
test "$(sparrow --version)" = "sparrow 0.7.4"
fixture="$repo/case-studies/payment/fixtures/g01-baseline.jsonl"
checker="$repo/tooling/payment/payment_compare.py"
python3 "$checker" input "$fixture" > "$tmp/input.jsonl"
for arm in before after; do
    files=("$tmp/$arm/"{main,ledger,wire}.ok)
    okkama fmt --check "${files[@]}"
    okkama check "${files[@]}"
    okkama build "${files[@]}" -o "$tmp/$arm.spb"
    sparrow check "$tmp/$arm.spb"
    for mode in 0 1; do
        run="$tmp/$arm-$mode"
        rc=0
        SPARROW_CORE_INTERPRET="$mode" sparrow run "$tmp/$arm.spb" \
            < "$tmp/input.jsonl" > "$run.jsonl" 2> "$run.stderr" || rc=$?
        printf '%s\n' "$rc" > "$run.exit"
        python3 "$checker" compare "$fixture" "$run.jsonl" --candidate-exit "$rc" | tee "$run.compare"
        test ! -s "$run.stderr"
    done
done
cmp "$tmp/before-0.jsonl" "$tmp/before-1.jsonl"
cmp "$tmp/before-0.jsonl" "$tmp/after-0.jsonl"
cmp "$tmp/before-0.jsonl" "$tmp/after-1.jsonl"
sha256sum "$tmp/"{before,after}-{0,1}.jsonl
printf 'Raw calibration artifacts: %s\n' "$tmp"
```

## Next control, not run

Use an ordinary immutable `PaymentSummary` projection plus typed
`Payment.summary()`, with deliberate private fields and a narrow read API.
The timeline side should likewise expose a deliberate read-only observation,
not the mutable or private storage itself. Use the same event shape, transitions,
consumers' responsibilities, comparator and unchanged-source test as here.
Freeze each arm's own typed consumer source before the representation change.
Do not design the comparator arm to leak storage. Report snapshot materialization
and any lifecycle difference rather than treating caps and projections as
identical. Equal outcomes with zero consumer edits in both arms count as parity,
not a proven advantage for either feature.
