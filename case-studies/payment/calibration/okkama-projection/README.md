# Okkama / ordinary read-only projections: Δ2 calibration control

A deliberately designed comparator for the caps arm, not an accessor onto
the payment's private representation. `Payment.summary()` returns an
immutable `PaymentSummary` with selected read-only values.
`Payment.timeline()` returns ordered immutable `MovementObservation`
snapshots; it does not return the journal's private movement objects.
The wire consumers depend on these two projection types.

The setup patch substitutes ordinary projections for caps in the baseline.
It changes typed consumer source once, during arm setup. That setup is not
a representation change and is not included in the edit count, just as
choosing the cap's original public contract is not counted. Domain transition
rules, validation order, idempotency, and the private payment successor are
unchanged. Internal reads now use ordinary actions, not cap field syntax.

Delta 2 removes stored authorized/captured totals. Like the caps arm it
derives them from the authorization and full-capture movements. This uses
the G01 cardinality bound, not an assertion about partial-capture Δ1.
Only `ledger.ok` changes after the ordinary-projection baseline is frozen.
The public projection signatures and the two typed consumer source files are
byte-identical within this arm:

- `main.ok`: `05fc7cabb8301bb1b8d526b63f8c9d5b3826f0188b746b73a7919231d8db9bb0`
- `wire.ok`: `b0322d152fb7c5a4ed98cdc7df6aa42ce240855b70ed20e102b061df7c153038`

The original and changed forms built with official Okkama v0.7.4. Each
passed all 16 G01 responses on Sparrow JIT and interpreter. Every raw G01
stdout stream was byte-identical across both mechanisms, representations
and engines, SHA-256 `cc0c391bb9b888ca9c5cdb971bf68e23f96da67e06e2b5d58cdfb0a776124e8e`.
An additional unscored differential trace of 2,818 responses also matched
byte-for-byte in all eight combinations. Reports and streams are distinct
from any timed benchmark.

**Parity in this calibration only:** zero consumer edits for both mechanisms
in this case. This is not a general H3 result. An ordinary projection
materializes the selected values at creation; the caps arm exposes separate
reads through a view. No allocation, lifetime or runtime equivalence is
inferred from byte-equivalent output.

## Reproduce

Use the same [official v0.7.4 archive and binaries][release] as the original
Okkama baseline. Set `repo` to an absolute path of the research checkout
containing the caps baseline, and `patches` to the absolute directory holding
both ordinary-projection patches. Use Bash:

```bash
set -euo pipefail
tmp=$(mktemp -d)
mkdir "$tmp/before" "$tmp/after"
for name in main ledger wire; do
    cp "$repo/implementations/okkama/$name.ok" "$tmp/before/"
done
patch -d "$tmp/before" -p3 < "$patches/ordinary-projection-baseline.patch"
cp "$tmp/before/"*.ok "$tmp/after/"
patch -d "$tmp/after" -p3 < "$patches/ordinary-projection-delta2.patch"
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

[release]: https://github.com/Okkama-lang/okkama/releases/tag/v0.7.4
