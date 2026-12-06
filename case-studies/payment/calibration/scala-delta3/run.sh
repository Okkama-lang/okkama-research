#!/usr/bin/env bash
# Public G01–G03 and separate authored guard/replay checks; no scored run.
set -euo pipefail
export LC_ALL=C TZ=UTC PYTHONDONTWRITEBYTECODE=1
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
repo=$(realpath "${1:?pass public research checkout}")
cli=$(realpath "${2:?pass scala-cli-1.10.1 bootstrapped jar}")
out=${3:?pass fresh output directory}
java=$(realpath "${JDK21_JAVA:-$(command -v java)}")
export JAVA_HOME="$(dirname -- "$(dirname -- "$java")")"
test "$(uname -s):$(uname -m)" = Linux:x86_64
mkdir -- "$out"
out=$(realpath "$out")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$root"
sha256sum -c SHA256SUMS
printf '%s  %s\n' \
  5d2a02798d12a75834d86c7127ebddd5cb09d66869babbd9de2ce78e38e5134c "$cli" \
  4b384afb65f3d79edb5b8d0a089e7d50073c954e7a0b2775fc4c47ca50355d70 "$java" \
  04c6a3549da9ce4b86d5c84c786709531dec5cb1f28389b719ec64bd75e023ac "$JAVA_HOME/lib/modules" | sha256sum -c
test "$("$java" -version 2>&1 | sed -n 1p)" = 'openjdk version "21.0.13.1" 2026-11-17'
"$java" -jar "$cli" version > "$out/scala-cli-version.txt"
grep -qx 'Scala CLI version: 1.10.1' "$out/scala-cli-version.txt"
grep -qx '//> using scala 3.3.7' src/Main.scala
grep -qx '//> using dep com.lihaoyi::ujson:4.3.2' src/Main.scala
commit=34ec59372bd73ca0efed04d3fbe66b640bf0d3c4
paths=(tooling/payment/payment_compare.py case-studies/payment/fixtures/{g01-baseline,g02-delta1,g03-allow-eligible,g03-per-refund-limit}.jsonl)
mkdir "$work/public" "$work/project"
git -C "$repo" archive "$commit" -- "${paths[@]}" | tar -xf - -C "$work/public"
(cd "$work/public"; sha256sum -c "$root/PUBLIC.sha256")
cp -R src tests "$work/project/"
export COURSIER_REPOSITORIES=https://repo.maven.apache.org/maven2
export COURSIER_CACHE="${COURSIER_CACHE:-$work/cache}"
{
    uname -srm
    "$java" -version
    python3 --version
    printf '%s\n' 'Scala compiler: 3.3.7' 'ujson_3: 4.3.2'
} > "$out/environment.txt" 2>&1
# Optional JVM proxy/TLS arguments go to Scala CLI only, never the candidate.
forbidden_jvm_flags() {
    test -z "${JAVA_TOOL_OPTIONS-}${JDK_JAVA_OPTIONS-}${_JAVA_OPTIONS-}"
}
forbidden_jvm_flags
buildargs=()
compileargs=(compile)
if [[ ${SCALA_OFFLINE:-0} == 1 ]]; then compileargs=(--power compile --offline); fi
if [[ -n ${SCALA_CLI_JVM_ARGS_FILE:-} ]]; then
    mapfile -t buildargs < "$SCALA_CLI_JVM_ARGS_FILE"
fi
"$java" "${buildargs[@]}" -jar "$cli" "${compileargs[@]}" "$work/project/src" "$work/project/tests" \
    --server=false --jvm system --workspace "$work/project" --print-classpath \
    > "$work/runtime-classpath" 2> "$out/compile.stderr"
cp=$(< "$work/runtime-classpath")
(cd "$COURSIER_CACHE"; sha256sum -c "$root/BUILD-DEPS.sha256") > "$out/build-deps.verify"
[[ "$cp" == *ujson_3-4.3.2.jar* && "$cp" == *scala3-library_3-3.3.7.jar* ]]
# Hash resolved runtime jars; omit transient directory paths.
tr ':' '\n' <<< "$cp" | while read -r item; do
    if [[ "$item" == *.jar ]]; then printf '%s  %s\n' "$(sha256sum "$item" | cut -d' ' -f1)" "${item##*/}"; fi
done | sort > "$out/runtime-jars.sha256"
test -s "$out/runtime-jars.sha256"
cmp "$root/RUNTIME.sha256" "$out/runtime-jars.sha256"
"$java" -cp "$cp" research.payment.PolicyCheck > "$out/policy-check.stdout" 2> "$out/policy-check.stderr"
test ! -s "$out/policy-check.stderr"
cat "$out/policy-check.stdout"
tool="$work/public/tooling/payment/payment_compare.py"
fixtures="$work/public/case-studies/payment/fixtures"
for scenario in g01-baseline g02-delta1 g03-allow-eligible g03-per-refund-limit; do
    stage=baseline; policy=baseline; flags=()
    case "$scenario" in
      g02*) stage=delta1; policy=allow-eligible;;
      g03*) stage=delta3; policy=${scenario#g03-}; flags=(--policy "$policy");;
    esac
    python3 "$tool" input "$fixtures/$scenario.jsonl" --stage "$stage" "${flags[@]}" > "$out/$scenario.input.jsonl"
    for presentation in production trace; do
      args=()
      if [[ "$presentation" == trace ]]; then args=(--trace-policy); fi
      base="$out/$scenario.$presentation"; rc=0
      "$java" -cp "$cp" research.payment.Composition "$policy" "$out/$scenario.input.jsonl" "${args[@]}" > "$base.stdout.jsonl" 2> "$base.stderr" || rc=$?
      printf '%s\n' "$rc" > "$base.exit"
      python3 "$tool" compare "$fixtures/$scenario.jsonl" "$base.stdout.jsonl" --stage "$stage" "${flags[@]}" --candidate-exit "$rc" | tee "$base.compare"
      test "$rc" = 0
    done
    test ! -s "$out/$scenario.production.stderr"
    cmp "$out/$scenario.production.stdout.jsonl" "$out/$scenario.trace.stdout.jsonl"
    case "$scenario" in
      g01*) test ! -s "$out/$scenario.trace.stderr";;
      g02*) printf '%s\n' 'refund-policy 100' | cmp - "$out/$scenario.trace.stderr";;
      g03*) printf '%s\n' 'refund-policy 31' 'refund-policy 30' | cmp - "$out/$scenario.trace.stderr";;
    esac
done
cmp "$out/g03-allow-eligible.input.jsonl" "$out/g03-per-refund-limit.input.jsonl"
! cmp -s "$out/g03-allow-eligible.production.stdout.jsonl" "$out/g03-per-refund-limit.production.stdout.jsonl"
(cd "$out"; find . -type f ! -name RECEIPTS.sha256 -print0 | sort -z | xargs -0 sha256sum > RECEIPTS.sha256)
