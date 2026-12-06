# G01 calibration checkpoint

This is adapter integration, not a scored experiment. The checked fixture is
[`g01-baseline.jsonl`](../../case-studies/payment/fixtures/g01-baseline.jsonl)
(SHA-256 `72a4a961709c0844bccf68f1e55ba8c7d65e4726a6fb2ef1208113b83a18feb0`).
It covers one deterministic serial ledger trace, not all valid inputs.

| Candidate | Observed toolchain | Host | Check |
| --- | --- | --- | --- |
| Go | go1.25.0 linux/amd64, standard library | Debian 13 x86-64 | 16/16, process exit 0 |
| Java | ECJ 3.39.0 targeting 21; OpenJDK 21.0.13.1; Jackson 2.18.3 | Debian 13 x86-64 | 16/16, process exit 0 |

Go's official Linux x86-64 archive used here had SHA-256
`2852af0cb20a13139b3448992e69b868e50ed0f8a1e5940ee1de9e19a123b613`.
Built with `GOTOOLCHAIN=local CGO_ENABLED=0 go build -trimpath`; the build is
outside the calibration run. Reproduce with the [Go candidate](../../implementations/go/)
and [shared runner](calibration-provenance.md#local-calibration-runner).

The [Java candidate](../../implementations/java/) pins compiler and JSON dependency
archive hashes. The runtime has been observed; OpenJDK javac has not been used.
