# Okkama recurring billing: B0 reference candidate

Reproducible **public calibration**, not a scored comparison. Independently
implemented from the [R13 domain and canonical schema][contract] at
`9914c3c4e780d6a424d0347cbfbe4a10370e9b87`. No Python oracle source or
private payment-pilot cases were used. This is a deterministic synthetic
in-memory case; no provider, credential, service, or customer data.

- `domain.ok`: immutable subscription/invoice objects, successors for
  state transitions, observational caps, typed commands/events/results.
- `ledger.ok`: persistent maps, first-result idempotency, ordered boundary
  processing, guarded transitions and read snapshots. Per-advance local
  cells accumulate immutable successor values; they are not public state.
- `wire.ok`: JSON parsing/projections kept outside business state.
- `main.ok`: one config file argument, one stdin request per line,
  one matching stdout receipt. It expects ingress checked by the harness
  and refuses non-B0 or non-single policy configuration.

Run from repository root with the [official Okkama v0.7.4 release][release]
on PATH (compiler and Sparrow from same package):

```sh
out=$(mktemp -d)
python3 case-studies/recurring-billing/implementations/okkama/check_t5.py \
  case-studies/recurring-billing/fixtures/t5-opening-replay.json \
  --out "$out/t5" --verify-linux-amd64-pins
```

Place these files under `case-studies/recurring-billing/implementations/okkama/`.
The fixture argument can be any path to the exact pinned bytes. On another
platform omit the Linux-only hash flag; the script still requires exact compiler
and engine versions and records binary SHA-256.

On Linux x86-64, release archive SHA-256
`b1d3fcaadaf85dc36bd73bc78ff39e679734f57b3088e0902baf8ad4324150c2`:
format, source check, build, Sparrow bytecode check and T5 all passed.
T5 yields 12/12 exact typed receipts in **each** engine, exit 0, empty
stderr, with identical stdout SHA-256
`1e6cc8de484525c18b0df346f9fedc5c5fdf3ec2a950819b3d73d40673ffb2af`.
The verification script stores input, output, status, tool identity, and
source hashes. It compares all receipt fields, types and array ordering; JSON
field order is ignored. This establishes only the pinned public T5 path.
It does not establish full B0 conformance; trial, retry, cancellation,
multisubscription ordering and horizon require additional canonical checks.
B1–B3, cross-language runs, scoring, performance and real billing are not
claimed.

[contract]: https://github.com/Okkama-lang/okkama-research/tree/9914c3c4e780d6a424d0347cbfbe4a10370e9b87/case-studies/recurring-billing
[release]: https://github.com/Okkama-lang/okkama/releases/tag/v0.7.4
