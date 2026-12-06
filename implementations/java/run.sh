#!/bin/sh
# Usage: sh run.sh BUILD_DIR < INPUT.jsonl
set -eu
[ "$#" -eq 1 ] || { echo 'Usage: sh run.sh BUILD_DIR' >&2; exit 2; }
out=$(CDPATH= cd -- "$1" && pwd)
p="$out/deps"
exec java -cp "$out/classes:$p/jackson-annotations-2.18.3.jar:$p/jackson-core-2.18.3.jar:$p/jackson-databind-2.18.3.jar" Main
