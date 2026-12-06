# H2: what happens when the new value is ignored?

This is a **local calibration**, not a preregistered comparative trial. The two
Okkama arms use identical callers and guards; only the transition primitive
varies (successor vs a fresh value from an ordinary action). Rust is a
separate control using a shared-borrow receiver and `Result<Payment, DomainError>`.
It is not a substitute for the matched Okkama pair.

| Caller behavior | Okkama successor | Okkama ordinary action | Rust default | Rust with `-D unused-must-use` |
| --- | --- | --- | --- | --- |
| Drop the result with a bare call | Semantic error | Accepts; stale state remains | Warns, then accepts; stale state remains | Rejects via lint |
| Explicitly ignore with `let _` | Semantic error in this case | Accepts; stale state remains | Accepts; stale state remains | Accepts; stale state remains |
| Use the result for an audit, but publish the old value as current | Accepts the wrong publication | Same | Same | Same |
| Use new value as current and old one as history | Accepts; correct | Same | Same | Same |
| Request an invalid transition while using the result | Guard rejects it at runtime | Same | Same | Same |

**Interpretation:** requiring use of a successor result closes a specific gap
where a transition computed a new immutable value and the caller lost it. It
does not ensure that the caller publishes the new value or prevent legitimate
reads of the old value. In Rust the tested bare form can also be excluded by
an explicit build policy, which is not the same mechanism as a semantic error.
No ownership-consuming or typestate API was tested. The event count is a field
on the synthetic snapshot, not an external persistence guarantee.

- [Okkama sources and reproducer](okkama/README.md): 14 callers × 2 arms,
  26 accepted checks and matching runs on both Sparrow engines, two targeted
  successor-use errors.
- [Rust sources and reproducer](rust/README.md): 14 callers × 2 lint policies,
  27 exact runtime traces, one targeted denial.
- [Selected raw evidence](evidence/): observed diagnostics, outputs and tool
  metadata. The per-language run scripts regenerate all local output.
