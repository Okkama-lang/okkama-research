#!/bin/sh
# Usage: sh build.sh BUILD_DIR
set -eu
[ "$#" -eq 1 ] || { echo 'Usage: sh build.sh BUILD_DIR' >&2; exit 2; }
src=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
mkdir -p "$1"
out=$(CDPATH= cd -- "$1" && pwd)
mkdir -p "$out/deps" "$out/classes"
cd "$out/deps"

download() {
    artifact=$1 path=$2
    if [ ! -f "$artifact" ]; then
        tmp=$(mktemp "$artifact.tmp.XXXXXX")
        if curl -fLsS --retry 2 -o "$tmp" "https://repo.maven.apache.org/maven2/$path/$artifact"; then
            mv "$tmp" "$artifact"
        else
            rm -f "$tmp"
            return 1
        fi
    fi
}

download ecj-3.39.0.jar org/eclipse/jdt/ecj/3.39.0
for c in annotations core databind; do
    download "jackson-$c-2.18.3.jar" "com/fasterxml/jackson/core/jackson-$c/2.18.3"
done
sha256sum -c "$src/dependencies.sha256"

compile_cp="jackson-annotations-2.18.3.jar:jackson-core-2.18.3.jar:jackson-databind-2.18.3.jar"
java -version
java -jar ecj-3.39.0.jar -version
java -jar ecj-3.39.0.jar --release 21 -proc:none \
    -cp "$compile_cp" -d "$out/classes" "$src/Main.java" "$src/PaymentLedger.java"
