# Java 21 Δ2 calibration: event-derived totals

**Unscored.** This is a within-Java setup/Δ2 pair on G01, not a result about Okkama
or a comparative claim. Δ1 and Δ3 are out of scope. The business requirements,
error ordering, observation types, and externally visible values stay fixed.

1. Apply `0001-java-observation-boundary.patch` to the original Java G01
   adapter. This is setup shared by both arms and not counted as Δ2. It extracts
   typed summary, timeline, and summaries clients into `PaymentViews.java`.
   They depend on the read-only `Observations` interface, not private records.
   The JSONL client `Main.java` stays unchanged.
2. Apply `0002-java-delta2-event-derived-totals.patch` atop that baseline to
   obtain the Δ2 arm. It touches only `PaymentLedger.java`: no stored authorized
   or captured total remains. The read view derives those from committed events
   and capture eligibility uses the same event-derived authorization.
   The status, history and idempotency indices remain; refunds stay zero
   because this is the original baseline. Replays never append a second event.
3. Build and run each arm separately with the commands in
   `implementations/java/README.md`, using the same G01 fixture, Java runtime,
   compiler and library digests. Both patches were checked with `git apply`.

Both arms compiled with ECJ 3.39.0 (`--release 21`) and ran on OpenJDK
`21.0.13.1+2-1-deb13u1-Debian`, Linux x86-64, Jackson 2.18.3. The common
runner (`tooling/payment/run_calibration.py --case g01`) matched all
16 output rows for each, exit 0. Raw output is byte-identical across the pair
(SHA-256 `d0c992f567476255749c82b23914ffc51b976c54c681210f1850aff490f142c2`).
Expected fixture SHA-256:
`72a4a961709c0844bccf68f1e55ba8c7d65e4726a6fb2ef1208113b83a18feb0`.

These client-source digests match in both arms (explicitly checked with `cmp`):

| Frozen client source | SHA-256 |
| --- | --- |
| `Main.java` | `3c60c43af7abbfc418baf471b7112593ad6c44d45c8a5d3d6785e288107e1524` |
| `PaymentViews.java` | `d103a6e8f16bf9d024f40d793599484bafba26642b236b8d198dd9912b1b9750` |

There are **zero edits to the frozen Java clients**, no composition-root edits,
and no API changes in this calibration. This demonstrates that ordinary Java
encapsulation can preserve the tested contract; no caps arm was run here, so
between-arm parity or superiority cannot yet be assessed. Scanning events may
change cost; no performance measurement or equivalence claim was made.
