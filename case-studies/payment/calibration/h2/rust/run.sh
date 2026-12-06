#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p artifacts
rustc +1.89.0 --version --verbose > artifacts/compiler.txt
sha256sum model.rs cases/*.rs > artifacts/input.sha256
printf 'policy\tcase\tcompile\trun\n' > artifacts/results.tsv
printf 'working directory: research-rust-h2\n' > artifacts/commands.txt
for policy in default deny; do
  flags=()
  if [ "$policy" = deny ]; then flags=(-D unused-must-use); fi
  for source in cases/*.rs; do
    case_id=${source##*/}
    case_id=${case_id%.rs}
    stem=artifacts/$policy-$case_id
    bin="$stem.bin"
    printf '%q ' rustc +1.89.0 --edition=2024 "${flags[@]}" "$source" -o "$bin" >> artifacts/commands.txt
    printf '\n' >> artifacts/commands.txt
    status=0
    rustc +1.89.0 --edition=2024 "${flags[@]}" "$source" -o "$bin" > "$stem.compile.stdout" 2> "$stem.compile.stderr" || status=$?
    run=NA
    if [ "$status" -eq 0 ]; then
      printf './%q\n' "$bin" >> artifacts/commands.txt
      run=0
      "./$bin" > "$stem.run.stdout" 2> "$stem.run.stderr" || run=$?
    fi
    printf '%s\t%s\t%s\t%s\n' "$policy" "$case_id" "$status" "$run" >> artifacts/results.tsv
  done
done
