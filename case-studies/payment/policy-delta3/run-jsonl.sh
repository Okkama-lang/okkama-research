#!/bin/sh
set -eu
[ "$#" -eq 1 ] || { echo "usage: sh run-jsonl.sh research-repo-root" >&2; exit 2; }
repo=$(cd "$1" && pwd)
cd "$(dirname "$0")"
test "$(okkama --version)" = 'okkama 0.7.4'
test "$(sparrow --version)" = 'sparrow 0.7.4'
run_dir=$(mktemp -d)
trap 'rm -rf "$run_dir"' EXIT
compare="$repo/tooling/payment/payment_compare.py"
fixtures="$repo/case-studies/payment/fixtures"
for scenario in g01-baseline g02-delta1; do
    stage=baseline
    [ "$scenario" != g02-delta1 ] || stage=delta1
    fixture="$fixtures/$scenario.jsonl"
    python3 "$compare" input "$fixture" --stage "$stage" > "$run_dir/$scenario.input"
done
for arm in S A; do
    set -- "arms/$arm.ok" scaffold.ok policies.ok composition/allow.ok jsonl/main.ok jsonl/ledger.ok jsonl/wire.ok
    okkama fmt --check "$@"
    okkama check "$@"
    okkama build "$@" -o "$run_dir/$arm.spb"
    sparrow check "$run_dir/$arm.spb"
    for scenario in g01-baseline g02-delta1; do
        stage=baseline
        [ "$scenario" != g02-delta1 ] || stage=delta1
        fixture="$fixtures/$scenario.jsonl"
        for mode in 0 1; do
            output="$run_dir/$arm-$mode-$scenario.stdout"
            rc=0
            SPARROW_CORE_INTERPRET=$mode sparrow run "$run_dir/$arm.spb" < "$run_dir/$scenario.input" > "$output" 2> "$run_dir/$arm-$mode-$scenario.stderr" || rc=$?
            test ! -s "$run_dir/$arm-$mode-$scenario.stderr"
            printf '%s engine %s %s: ' "$arm" "$mode" "$scenario"
            python3 "$compare" compare "$fixture" "$output" --stage "$stage" --candidate-exit "$rc"
            cmp "$run_dir/S-0-$scenario.stdout" "$output"
        done
    done
done
