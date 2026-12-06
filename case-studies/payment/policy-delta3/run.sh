#!/bin/sh
set -eu
cd "$(dirname "$0")"
test "$(okkama --version)" = 'okkama 0.7.4'
test "$(sparrow --version)" = 'sparrow 0.7.4'
run_dir=$(mktemp -d)
trap 'rm -rf "$run_dir"' EXIT
for arm in S A; do
    for case_name in smoke delta1; do
        set -- "arms/$arm.ok" scaffold.ok policies.ok consumer.ok "controls/$case_name.ok"
        okkama fmt --check "$@"
        okkama check "$@"
        okkama build "$@" -o "$run_dir/$arm.spb"
        sparrow check "$run_dir/$arm.spb"
        for mode in 0 1; do
            SPARROW_CORE_INTERPRET=$mode sparrow run "$run_dir/$arm.spb" > "$run_dir/$arm-$mode.stdout" 2> "$run_dir/$arm-$mode.stderr"
            test ! -s "$run_dir/$arm-$mode.stderr"
            cmp "controls/$case_name.expected" "$run_dir/$arm-$mode.stdout"
            printf '%s engine %s: matched public %s control\n' "$arm" "$mode" "$case_name"
        done
    done
done
