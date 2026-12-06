# Payment Evolution Pilot: unscored calibration changes

Apply each experiment in its own scratch checkout of
[`55813e73`](https://github.com/Okkama-lang/okkama-research/tree/55813e737e992e68163090d704435d005e76c789).
Keep the baseline on the original contract; never stack alternatives unless the
experiment's own recipe says so. Passing this fixture is a behavior check,
not evidence of maintainability across teams or of general language superiority.

## Δ2: separate the representation from the observation contract

- [Okkama cap](okkama-cap/README.md) and [ordinary immutable projection](okkama-projection/README.md):
  same transitions and G01 responses, no edits to the corresponding declared
  consumer source in either arm. Both Sparrow modes passed before and after;
  all eight outputs were byte-identical. This calibration case is **parity**.
- [Java](java/README.md), [Scala](scala/verification.md), [Rust](rust/README.md), [Go](go/README.md):
  moving totals from stored fields to derived observations also preserved each
  arm's declared consumers and G01 output. Setup edits, where needed, are
  explicit and precede the representation-only change.

These results apply to the designated summary/timeline consumers, not all
conceivable callers. Runtime costs have not been compared. A separate [typed
case design for H2](../../../methodology/payment-h2-calibration-design.md)
specifies where static rejection, warnings and dynamic domain errors will be
distinguished.

## Δ1: partial capture and refunds

[Go variant](go-delta1/) implements a changed contract without altering the G01
baseline. From repository root, using Go 1.25.0 Linux x86-64:

```sh
set -eu
export GOTOOLCHAIN=local
git_root=$(pwd)
arm=case-studies/payment/calibration/go-delta1
d=$(mktemp -d)
go test "$arm/main.go" "$arm/main_test.go"
go build -o "$d/adapter" "$arm/main.go"
for scenario in g01 g02; do
  python3 "$git_root/tooling/payment/run_calibration.py" --case "$scenario" \
    --out "$d/$scenario" --candidate go-delta1 --toolchain "$(go version)" -- "$d/adapter"
done
```

The existing G01 trace produced the same 16 answers and G02 produced the expected
15. Other legitimate G01-era expectations may change: a valid partial capture
now succeeds, and refunds can occur after full capture. These are intended
contract differences, not regressions.
