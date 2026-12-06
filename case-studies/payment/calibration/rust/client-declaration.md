# Pre-change client declaration

Rust Δ2 calibration: the frozen read-only query client is
`implementations/rust/src/consumer.rs`. Its baseline SHA-256 is
`04689550a143d70012a5b59a88a030ad0511d1429282fd32054e31692439c9b3`, computed
after separating the observation boundary and before copying and changing
payment storage. The client calls the same typed summary, summaries, and
timeline methods in both snapshots, and never reads the stored payment.
