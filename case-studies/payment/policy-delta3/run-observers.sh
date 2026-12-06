#!/bin/sh
set -eu
cd "$(dirname "$0")"
test "$(okkama --version)" = 'okkama 0.7.4'
test "$(sparrow --version)" = 'sparrow 0.7.4'
run_dir=$(mktemp -d)
trap 'rm -rf "$run_dir"' EXIT
for arm in S A; do
    for presentation in visible muted; do
        set -- "arms/$arm.ok" scaffold.ok policies.ok exact-observer.ok controls/observe.ok "controls/observer-$presentation.ok"
        okkama fmt --check "$@"
        okkama check "$@"
        okkama build "$@" -o "$run_dir/$arm-$presentation.spb"
        sparrow check "$run_dir/$arm-$presentation.spb"
        for mode in 0 1; do
            output="$run_dir/$arm-$mode-$presentation"
            SPARROW_CORE_INTERPRET=$mode sparrow run "$run_dir/$arm-$presentation.spb" > "$output.stdout" 2> "$output.stderr"
            cmp controls/observer-recorded.expected "$output.stderr"
            if [ "$presentation" = visible ]; then
                cmp controls/observer-visible.expected "$output.stdout"
                sed '/^dispatch /d' "$output.stdout" > "$output.domain"
            else
                cmp "$run_dir/$arm-$mode-visible.domain" "$output.stdout"
            fi
            printf '%s engine %s %s: exact observation and dispatch order matched\n' "$arm" "$mode" "$presentation"
        done
    done
done
