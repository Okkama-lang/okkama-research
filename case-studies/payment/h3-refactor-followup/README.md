# Two strict representation refactors: caps and immutable projections

Both new public exploratory cases qualified on both arms. A cap and a
well-designed immutable projection each preserved their own full declared
surface and existing typed clients in these two cases. This is strict
compatibility parity, not a general result about maintainability.

| Case | Private change, applied symmetrically | Existing G01 / new fixture receipts, per cell |
|---|---|---:|
| H3R-01 | Split captured total into two private integer components; reconstitute at the observation boundary. This does not add partial capture to G01. | 16 / 62 |
| H3R-02 | Replace the journal array with an immutable map keyed by insertion ordinal; reconstruct ordinal traversal before the same public ordering. Equal operation keys are not coalesced. | 16 / 7 |

Cells are treatment × before/after × backend, eight per case. Each case
had byte-identical CLI receipts across its cells; the reported underlying
fixture sizes are not inflated by replaying the same controls. The additional
external consumer was separately built from unchanged bytes in another module
for every cell. It compared old and new snapshot reads and verified that two
events with the same timestamp and operation key remained distinct and ordered.
In total, 16 executions of that downstream consumer passed.

The scope-specific AST inventory checks every producer top-level declaration,
including unrelated constructors, and includes their parameter order, names,
and types (including shorthand field types). It excludes private fields
and hidden actions from the signature comparison but not from the separate
source review. No new module-public declarations or constructor changes
were required. Direct imported-client access to the refactored private
data failed with the expected semantic diagnostic. The gate also rejected
diagnostic controls containing either a new top-level enum or a changed
constructor parameter before source behavior was compared.

Okkama's cap kept the read interface named and separate; the ordinary
projection achieved equivalent observed isolation using deliberately designed
data objects and actions. Neither implementation needed consumer edits.
The two original excluded cases in the
[December 10 primary report](../../../papers/payment-primary-h2-h3.md)
stay excluded. These are new, open synthetic controls, not an update to the
original tally. The two variants per case were developed symmetrically by
one AI worker per case and checked separately with the common runner.
No human comprehension, time, memory, or independent retention/identity
claims are made.

## Replay

Use the full official [Okkama 0.7.4 Linux x86-64 package](https://github.com/Okkama-lang/okkama/releases/tag/v0.7.4).
The package and binary checksums are documented in the
[paired baseline](../h3-baseline/README.md). From repository root:

```bash
case-studies/payment/h3-refactor-followup/run.sh \
  /path/to/okkama-0.7.4-linux-x86_64 \
  case-studies/payment/h3-baseline
```

The runner pins baseline, fixture, toolchain binary and external client
bytes, compares the scoped declaration inventory, checks code with the front
end, runs both engines, and compares typed receipts, bytes and diagnostics.
The two independent AST and downstream execution receipts are in `gate/`.
