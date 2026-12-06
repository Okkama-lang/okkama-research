# Scala Δ2 calibration: observation contract unchanged

Checked against the original G01 oracle at research source
`ef94545828b4b3f78d1a452039b3629d1adbb83f`. Both scratch arms started with
no `.scala-build`. Using Scala CLI 1.10.1 / Scala 3.3.7 / ujson 4.3.2 and
Debian OpenJDK 21.0.13.1 on Linux x86_64, each produced exit 0 and
`PASS: 16 response(s)` with the original comparator, no change to fixtures.
The exact run is the repository's Scala README recipe for each arm, with
`--suppress-outdated-dependency-warning` added to suppress a tool hint.

- Predeclared typed client `Main.scala` unchanged by byte comparison; its
  SHA-256 in both arms is
  `d6a5362e3e3cd741fedf06fdfd7b02384d269cac6cac5ce4c6e9e0c1ba874ff6`.
- Old observation methods and typed views unchanged; zero consumer source
  changes. Only `Ledger.scala` changes (+14/−19); `State` enum payloads
  change and are not part of the predeclared observation contract.
- Raw input SHA-256:
  `ed5bf2aa0937cb140e881d5af70a99872126aeec798955f22f28ffed16991b21`.
- Stdout byte-identical across arms, SHA-256:
  `bf9096d0e536a55aca37a06a8c5e38e20815f08e4a73947b59110db9c169fe6f`.
- Both stderr files empty. No timing data collected.

The original keeps authorized/captured totals in status payloads. The
variant keeps status tags, the same accepted movement vector, and unchanged
replay history, deriving authorized/captured totals from the movement vector
and using the derived amount as the capture limit. Refunded remains zero
because baseline refunds do not exist. A decline event records the requested
amount as before but does not contribute to any total.

Outcome: one unchanged-client calibration for a conventional Scala typed
projection. If another arm also needs zero consumer edits, that result is
parity, not an advantage. G01 is public calibration, not held-out evidence.
