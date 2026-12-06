#!/usr/bin/env bash
# Public test recipe, never a sealing command.
set -euo pipefail
export LC_ALL=C TZ=UTC PYTHONDONTWRITEBYTECODE=1
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
repo=$(realpath "${1:?pass public research checkout}")
archive=$(realpath "${2:?pass official release archive}")
out=${3:?pass a fresh output directory}
test "$(uname -s):$(uname -m)" = Linux:x86_64
mkdir -- "$out"
out=$(realpath "$out")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mapfile -t pin < <(python3 -c 'import json,sys; p=json.load(open(sys.argv[1])); print(*(p[k] for k in ("research_commit","archive_sha256","okkama_sha256","sparrow_sha256")),sep="\n")' "$root/pins.json")
test "${#pin[@]}" -eq 4
commit=${pin[0]}
test "$(git -C "$repo" rev-parse --verify "$commit^{commit}")" = "$commit"
printf '%s  %s\n' "${pin[1]}" "$archive" | sha256sum -c
mkdir "$work/src" "$work/toolchain" "$work/home"
tar -xzf "$archive" -C "$work/toolchain"
toolchain="$work/toolchain/okkama-0.7.4-linux-x86_64"
mapfile -t paths < "$root/paths.txt"
git -C "$repo" archive "$commit" -- "${paths[@]}" | tar -xf - -C "$work/src"
python3 "$root/inventory.py" "$repo" "$work/src" > "$out/candidate-inventory.json"
cmp "$root/candidate-inventory.json" "$out/candidate-inventory.json"
( cd "$toolchain"; printf '%s  %s\n' "${pin[2]}" bin/okkama "${pin[3]}" bin/sparrow | sha256sum -c )
pythonpath=$(dirname -- "$(command -v python3)")
# Keep the release and Python discovery, but drop caller settings.
env -i HOME="$work/home" TMPDIR="$work" LC_ALL=C TZ=UTC PYTHONDONTWRITEBYTECODE=1 \
    PATH="$toolchain/bin:$pythonpath:/usr/bin:/bin" \
    /bin/bash "$root/run-controls.sh" "$work/src" "$toolchain" "$out" | tee "$out/run.log"
(cd "$out"; find . -type f ! -name RECEIPTS.sha256 -print0 | sort -z | xargs -0 sha256sum > RECEIPTS.sha256)
