# H1: aliasing and native collection boundaries

This extension records three concrete cases by category, not a proof of deep
immutability or evidence about defect rates. It uses Okkama/Sparrow 0.7.4
from the official Linux x86-64 release
(`ff74aa0aaf2ef922e3928179ca26634ef4c72faf`) and an optional Java 21
comparison. The existing conversion, field-in-action, and exhaustive-match
cases are not modified.

| Entry | Okkama negative | Allowed control on Sparrow JIT and interpreter | Classification |
| --- | --- | --- | --- |
| EC-04: change an object through an alias | [`alias.value = 3`](cases/alias-bad.ok) on an ordinary alias is rejected at `alias`: “Only "self.field" may be assigned; object fields are not mutable.” | [A successor returns a fresh snapshot](cases/alias-good.ok); a retained alias observes `2`, the returned value observes `3`. | Targeted assignment statically excluded; positive snapshot behavior observed. |
| EC-05: overwrite an aliased native array index | [`alias[0] = 3`](cases/array-bad.ok) is rejected at `=` with “Expect ";" after expression.” | [Append constructs a new array](cases/array-good.ok); the old alias has length `1`, the new array length `2` and appended value `3`. | Indexed assignment syntax statically excluded; native array snapshot behavior observed. |
| EC-06: overwrite an aliased native map key | [`alias["regular"] = 3`](cases/map-bad.ok) is rejected at `=` with the same parser diagnostic. | [Merging a replacement mapping](cases/map-good.ok) preserves the old alias value `2`; the new map reads `3`. | Indexed assignment syntax statically excluded; native map snapshot behavior observed. |

[Exact compiler stderr and runtime stdout](expected/) are stored per example.
The two collection diagnostics are generic parser diagnostics, not explicit
immutability errors. The positive controls are part of the evidence: a
parser error alone cannot demonstrate alias preservation.

## Java 21 controls

- The same [record-style successor](comparators/alias-good.java) preserves
  the old alias, and [direct reassignment](comparators/alias-bad.java)
  fails in the compiler because the record field is final. This is parity
  for these representations; it does not make every Java object a record.
- A [native Java array alias](comparators/array.java) can write the element
  and the old name observes `3`. With the separate unmodifiable `List.of`
  API, the program compiles, `set` throws `UnsupportedOperationException`,
  and a copied/list-wrapped result preserves the original alias. This is an
  optional library choice, not a behavior of all Java arrays or lists.
- [`Map.of`](comparators/map.java) can prevent replacement through its
  mutator at runtime: the call compiles and throws
  `UnsupportedOperationException`. Copy/replace/`Map.copyOf` preserves
  the original alias. There is no claim about arbitrary Java maps.

These probes use flat scalar values. They do not characterize mutable
resources reachable through objects, constructors, unsafe/foreign code,
concurrent writers, user-defined collection abstractions, or how often
developers make a mistake. A new successor value is also not evidence
that the caller chooses it as the current application state. No Go, Rust,
or Scala equivalents were executed.

## Reproduce

Put official Okkama and Sparrow 0.7.4 on PATH in Linux x86-64, then:

```sh
sha256sum -c SHA256SUMS
bash verify.sh
bash verify.sh --java  # also reproduce the Java 21 checks
```

The verifier pins both Okkama executables, checks positive formatting,
source and bytecode, then asserts exact stdout on each mode. The rejected
sources are intentionally syntactically invalid; checking formatter success
on those is not a requirement. Negatives require exit 1, empty stdout,
and exact compiler stderr. The optional Java checks used the source-file
launcher on OpenJDK `21.0.13.1+2-1-deb13u1-Debian`. No performance or
participants were involved.
