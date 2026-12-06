#!/bin/sh
set -eu
[ "$#" -eq 1 ] || { echo "usage: sh run-delta3.sh research-repo-root" >&2; exit 2; }
repo=$(cd "$1" && pwd)
cd "$(dirname "$0")"
test "$(okkama --version)" = 'okkama 0.7.4'
test "$(sparrow --version)" = 'sparrow 0.7.4'
run_dir=$(mktemp -d)
trap 'rm -rf "$run_dir"' EXIT
compare="$repo/tooling/payment/payment_compare.py"
fixtures="$repo/case-studies/payment/fixtures"
for arm in S A; do
    for composition in allow limit traced-allow traced-limit; do
        set -- "arms/$arm.ok" scaffold.ok policies.ok "composition/$composition.ok" jsonl/main.ok jsonl/ledger.ok jsonl/wire.ok
        okkama fmt --check "$@"
        okkama check "$@"
        okkama build "$@" -o "$run_dir/$arm-$composition.spb"
        sparrow check "$run_dir/$arm-$composition.spb"
    done
    for scenario in g02-delta1 g03-allow-eligible g03-per-refund-limit; do
        case "$scenario" in
            g02-delta1) policy=allow; stage=delta1; set --; trace=policy-g02;;
            g03-allow-eligible) policy=allow; stage=delta3; set -- --policy allow-eligible; trace=policy-g03;;
            g03-per-refund-limit) policy=limit; stage=delta3; set -- --policy per-refund-limit; trace=policy-g03;;
        esac
        fixture="$fixtures/$scenario.jsonl"
        python3 "$compare" input "$fixture" --stage "$stage" "$@" > "$run_dir/$scenario.input"
        for mode in 0 1; do
            for composition in "$policy" "traced-$policy"; do
                path="$run_dir/$arm-$mode-$scenario-$composition"
                rc=0
                SPARROW_CORE_INTERPRET=$mode sparrow run "$run_dir/$arm-$composition.spb" < "$run_dir/$scenario.input" > "$path.stdout" 2> "$path.stderr" || rc=$?
                printf '%s engine %s %s %s: ' "$arm" "$mode" "$scenario" "$composition"
                python3 "$compare" compare "$fixture" "$path.stdout" --stage "$stage" "$@" --candidate-exit "$rc"
                case "$composition" in
                  traced-*)
                    cmp "controls/$trace.expected" "$path.stderr"
                    cmp "$run_dir/$arm-$mode-$scenario-$policy.stdout" "$path.stdout"
                    ;;
                  *) test ! -s "$path.stderr";;
                esac
                cmp "$run_dir/S-0-$scenario-$policy.stdout" "$path.stdout"
            done
        done
    done
done
cmp "$run_dir/g03-allow-eligible.input" "$run_dir/g03-per-refund-limit.input"
