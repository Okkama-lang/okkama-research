# W1 equal-work correctness gate: original Go, Rust and Scala

Public-development data only. This completes the additional W1
correctness-only preflight for the original G01 Go, Rust and Scala
candidate sources at `1c3d6f6aca3c4e0a5a38d56989b24a84b3f08143` (not any
calibration Δ1/Δ2/Δ3 snapshots). Input is the same fixture as the original
Python/Java/Okkama correctness check: seed 23, 64 accounts, 483 commands
(336 writes, 147 reads), 80 exact replays, 16 key conflicts, 96 unique posts
and 64 final payment summaries. The input SHA-256 is
`c68f63ada18059d8f6ba4b9465c9b42bbf349ef2492cc9b1ea7cd79b5485780f`.

All four processes and verifiers exited 0 with empty candidate stderr on
G01 and W1. G01 passed 16/16 in each case. W1 all pass with canonical
SHA-256 `989a6861d665ad665f318734b6c270374bbb1afd2b878a3e345fc6f25ee5f4f3`.
The oracle is an extra independent implementation, not a scored language
candidate. Raw SHA-256 below distinguishes byte-level formatting from
canonical equality.

| Candidate | G01 raw SHA-256 | W1 raw SHA-256 |
| --- | --- | --- |
| Go | `cc0c391bb9b888ca9c5cdb971bf68e23f96da67e06e2b5d58cdfb0a776124e8e` | `530231c4b6107d20f3c7ceee689df19ad173bfd508743a9f875da42cf4dfbb31` |
| Rust | `cc0c391bb9b888ca9c5cdb971bf68e23f96da67e06e2b5d58cdfb0a776124e8e` | `530231c4b6107d20f3c7ceee689df19ad173bfd508743a9f875da42cf4dfbb31` |
| Scala | `bf9096d0e536a55aca37a06a8c5e38e20815f08e4a73947b59110db9c169fe6f` | `ba979d91434ec994349d3cb6fa33765a11ae3421fa996ac7333d5346b2e74f3b` |
| Python replay oracle | `d0c992f567476255749c82b23914ffc51b976c54c681210f1850aff490f142c2` | `db050e66d1dd76e2dcee8b3bdace6b0463607ba1480602872359fc14925c6b5a` |

This establishes equal observable work on these deterministic samples,
not internal instruction equivalence, correctness on arbitrary traces,
or readiness of any timing protocol. No speed, memory, or ranking
measurements were made. Rust's standard compiler progress text is not
benchmark data.

## Reproduce

Linux x86_64, Python 3.12.16 used. Prime the dependency caches once from
the locked sources and keep runtime verification offline:

- Go official `go1.25.0.linux-amd64.tar.gz` SHA-256
  `2852af0cb20a13139b3448992e69b868e50ed0f8a1e5940ee1de9e19a123b613`.
  Extract the whole tree and set `GO_BIN` to its `bin/go`, not a wrapper.
  The candidate uses only standard library, linux/amd64, CGO disabled.
- Install official Rust 1.89.0 for `x86_64-unknown-linux-gnu` via rustup.
  Rust full commit `29483883eed69d5fb4db01964cdf2af4d86e9cb2`, Cargo commit
  `c24e1064277fe51ab72011e2612e556ac56addf7`. Cargo.lock SHA-256
  `3f209ad027e7dbf2801aab8a16223892a051da04535e162cf449786d0b8cbf78`.
  Prime the exposed `CARGO_HOME` with
  `cargo +1.89.0 fetch --locked --manifest-path "$src/implementations/rust/Cargo.toml"`.
- Use the bootstrapped Scala CLI 1.10.1 jar and Debian OpenJDK
  `21.0.13.1+2-1-deb13u1-Debian`. Prime `COURSIER_CACHE` with Maven Central
  only (`COURSIER_REPOSITORIES=https://repo.maven.apache.org/maven2`), compiling a
  copy of just the verified candidate's two Scala sources with
  `"$JDK21_JAVA" -jar "$SCALA_CLI_JAR" compile "$scala_copy" --server=false --jvm system`.
  If a TLS proxy is used to fetch, scope any truststore overrides to that
  tooling process only. The offline run injects no truststore or JVM
  options into the candidate. `BUILD-DEPS.sha256` checks the compiler and
  jars before use; `RUNTIME.sha256` checks the resolved candidate classpath.
  The runner hashes the Scala CLI jar and JDK launcher/modules. The CLI
  tool's default Scala version is irrelevant: the original source pins
  Scala **3.3.7** and ujson **4.3.2**, independently verified by jar digests.

Given a clean public research checkout, stage only named inputs:

```bash
bundle=/absolute/path/to/this/folder
repo=/absolute/path/to/public/okkama-research
src=$(mktemp -d)
mapfile -t paths < <(cut -d' ' -f3- "$bundle/SOURCE.git-blobs")
git -C "$repo" archive 1c3d6f6aca3c4e0a5a38d56989b24a84b3f08143 -- "${paths[@]}" | tar -xf - -C "$src"
# Export absolute paths GO_BIN, RUSTUP_HOME, CARGO_HOME, JDK21_JAVA,
# SCALA_CLI_JAR, COURSIER_CACHE for the setup above.
bash "$bundle/verify.sh" "$src" ./w1-new-receipts
(cd ./w1-new-receipts && sha256sum -c RECEIPTS.sha256)
```

All build sources are copied to a fresh scratch workspace. Scala receives the
exact shared JSONL file as its existing CLI argument; Go and Rust read the
same file on stdin. The candidate runs are uninstrumented. The runner keeps
actual stdout, stderr, status, verifier receipts and source digests in its
fresh output directory, including failed candidate attempts. Input/output
receipts and recorded tool identities are sufficient for independent review;
the staging source, caches, toolchains and ephemeral build scripts/artifacts
are not deliverables.
