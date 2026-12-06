#!/usr/bin/env bash
# Correctness only: preserve every raw candidate attempt, no measurement.
set -euo pipefail
export LC_ALL=C TZ=UTC PYTHONDONTWRITEBYTECODE=1
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
source_tree=$(realpath "${1:?public source tree from 1c3d6f6a}")
out=${2:?fresh output directory}
mkdir -- "$out"
out=$(realpath -- "$out")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
[[ "$(uname -s):$(uname -m)" == Linux:x86_64 ]]
[[ -z "${JAVA_TOOL_OPTIONS-}${JDK_JAVA_OPTIONS-}${_JAVA_OPTIONS-}" ]]
go=$(realpath "${GO_BIN:?Go 1.25.0 binary}")
jdk_java=$(realpath "${JDK21_JAVA:-$(command -v java)}")
export JAVA_HOME="$(dirname "$(dirname "$jdk_java")")"
cli=$(realpath "${SCALA_CLI_JAR:?Scala CLI 1.10.1 bootstrapped jar}")
export RUSTUP_HOME=$(realpath "${RUSTUP_HOME:?Rust 1.89.0 rustup directory}")
cargo_cache=$(realpath "${CARGO_HOME:?primed Cargo home}")
scala_cache=$(realpath "${COURSIER_CACHE:?primed Coursier cache}")
rusthost="$RUSTUP_HOME/toolchains/1.89.0-x86_64-unknown-linux-gnu"
export PATH="$rusthost/bin:$PATH"
# Build copies prevent all cache/metadata writes to input directories.
export CARGO_HOME="$work/cargo-home" COURSIER_CACHE="$work/scala-cache"
mkdir -p "$CARGO_HOME" "$COURSIER_CACHE"
cp -R "$cargo_cache/registry" "$CARGO_HOME/"
cp -R "$scala_cache/." "$COURSIER_CACHE/"
export GOTOOLCHAIN=local GOFLAGS= GOENV=off GOWORK=off GOPROXY=off GOSUMDB=off
export GOCACHE="$work/go-cache" GOOS=linux GOARCH=amd64 CGO_ENABLED=0
export CARGO_TARGET_DIR="$work/rust-target" CARGO_NET_OFFLINE=true
export COURSIER_REPOSITORIES=https://repo.maven.apache.org/maven2
printf '%s  %s\n' \
b93cdfdbc72f1afc3f21498c80bf3d155a44a9b95e2d690c940511051574bc25 "$go" \
c6ac0142c05a60b0f6c15e1a118bd5ac3bd04924cd6dc0c328f501c5f86e4142 "$rusthost/bin/rustc" \
5b32bd53b8a08d8e206daed51f3fce40cdc0729038ff96bd0ca845596a2c1019 "$rusthost/bin/cargo" \
5d2a02798d12a75834d86c7127ebddd5cb09d66869babbd9de2ce78e38e5134c "$cli" \
4b384afb65f3d79edb5b8d0a089e7d50073c954e7a0b2775fc4c47ca50355d70 "$jdk_java" \
04c6a3549da9ce4b86d5c84c786709531dec5cb1f28389b719ec64bd75e023ac "$JAVA_HOME/lib/modules" | sha256sum -c > "$out/toolchains.verify"
(cd "$COURSIER_CACHE"; sha256sum -c "$root/BUILD-DEPS.sha256") > "$out/scala-build-jars.verify"
while read -r hash file; do
    [[ "$(git hash-object "$source_tree/$file")" == "$hash" ]]
    printf '%s  %s\n' "$hash" "$file"
done < "$root/SOURCE.git-blobs" > "$out/source.verify"
{
    uname -srm
    python3 --version
    "$go" version
    rustc --version --verbose
    cargo --version --verbose
    "$jdk_java" -version
    "$jdk_java" -jar "$cli" version
} > "$out/environment.txt" 2>&1
grep -qx 'Scala CLI version: 1.10.1' "$out/environment.txt"
grep -q '^rustc 1.89.0 (29483883e ' "$out/environment.txt"
[[ "$("$go" env GOVERSION)" = go1.25.0 ]]
for lang in go rust scala; do
    mkdir "$work/$lang"
    while read -r hash file; do
        if [[ "$file" == implementations/"$lang"/* ]]; then
            subpath=${file#implementations/"$lang"/}
            mkdir -p "$work/$lang/$(dirname "$subpath")"
            cp "$source_tree/$file" "$work/$lang/$subpath"
        fi
    done < "$root/SOURCE.git-blobs"
done
tool="$source_tree/tooling/payment"
py="$source_tree/tooling/runtime-w1/w1.py"
g01="$source_tree/case-studies/payment/fixtures/g01-baseline.jsonl"
python3 "$tool/payment_compare.py" input "$g01" > "$out/g01.input.jsonl"
python3 "$py" generate --seed 23 --accounts 64 --out "$out/fixture" > "$out/generate.stdout"
printf '%s  %s\n' c68f63ada18059d8f6ba4b9465c9b42bbf349ef2492cc9b1ea7cd79b5485780f "$out/fixture/input.jsonl" | sha256sum -c
"$go" build -trimpath -o "$work/payment-go" "$work/go/main.go" > "$out/go.build.stdout" 2> "$out/go.build.stderr"
cargo build --locked --offline --manifest-path "$work/rust/Cargo.toml" > "$out/rust.build.stdout" 2> "$out/rust.build.stderr"
"$jdk_java" -jar "$cli" --power compile --offline "$work/scala" --server=false --jvm system --workspace "$work/scala" --print-classpath > "$work/scala-classpath" 2> "$out/scala.build.stderr"
cp=$(< "$work/scala-classpath")
tr ':' '\n' <<< "$cp" | while read -r item; do
    if [[ "$item" == *.jar ]]; then printf '%s  %s\n' "$(sha256sum "$item" | cut -d' ' -f1)" "${item##*/}"; fi
done | sort > "$out/scala-runtime-jars.sha256"
cmp "$root/RUNTIME.sha256" "$out/scala-runtime-jars.sha256"
failed=0
for lang in go rust scala python; do
    for fixture in g01 w1; do
        if [[ "$fixture" = g01 ]]; then in="$out/g01.input.jsonl"; else in="$out/fixture/input.jsonl"; fi
        case "$lang" in
            go) launcher=("$work/payment-go");;
            rust) launcher=("$CARGO_TARGET_DIR/debug/payment-pilot");;
            scala) launcher=("$jdk_java" -cp "$cp" research.payment.Main "$in");;
            python) launcher=(python3 "$tool/payment_oracle.py" "$in");;
        esac
        base="$out/$lang.$fixture"; rc=0; check=0
        "${launcher[@]}" < "$in" > "$base.stdout.jsonl" 2> "$base.stderr" || rc=$?
        printf '%s\n' "$rc" > "$base.exit"
        if [[ "$fixture" = g01 ]]; then
            python3 "$tool/payment_compare.py" compare "$g01" "$base.stdout.jsonl" --candidate-exit "$rc" > "$base.check" 2> "$base.check.stderr" || check=$?
        else
            python3 "$py" verify --fixture "$out/fixture" --actual "$base.stdout.jsonl" --candidate-exit "$rc" --tooling "$tool" > "$base.check" 2> "$base.check.stderr" || check=$?
        fi
        printf '%s\n' "$check" > "$base.check.exit"
        [[ "$rc" == 0 && "$check" == 0 && ! -s "$base.stderr" ]] || failed=1
    done
done
python3 - "$out" <<'PY' || failed=1
import json,pathlib,sys
out=pathlib.Path(sys.argv[1])
for lang in ("go","rust","scala","python"):
    record=json.loads((out/f"{lang}.w1.check").read_text())
    assert record["canonical_output_sha256"]=="989a6861d665ad665f318734b6c270374bbb1afd2b878a3e345fc6f25ee5f4f3", record
PY
(cd "$out"; find . -type f ! -name RECEIPTS.sha256 -print0 | sort -z | xargs -0 sha256sum > RECEIPTS.sha256)
exit "$failed"
