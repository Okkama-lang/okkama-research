# Scala Δ2 calibration pairing

Before changing the candidate's storage, declare the unchanged typed consumer:
`implementations/scala/Main.scala` (SHA-256
`d6a5362e3e3cd741fedf06fdfd7b02384d269cac6cac5ce4c6e9e0c1ba874ff6`).
It consumes `Ledger.summary`, `Ledger.timeline`, and `Ledger.summaries` and
the typed `Summary` and `Event` views. Its write adapter remains unchanged
too. The promised experimental client contract is those methods and view
types, not every package implementation symbol the compiler makes visible.

Both arms build the entire candidate afresh, run the prevalidated input from
the same baseline fixture at ef94545828b4b3f78d1a452039b3629d1adbb83f, keep
stdout/stderr and the real exit status, and use the same checked-in baseline
comparator. Δ2 must preserve output values, timeline order and summaries
membership. We additionally check exact stdout bytes for this fixture.
