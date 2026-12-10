# Equality: observed release behavior versus the #1348 design

This is a bounded model and a release observation, not a compiler fix
or an argument that the two behaviors agree.

Consider `Outcome = (pending, accepted(quote is Pricing), rejected(reason is string))`.
Take role-typed `Pricing` to be noncomparable in the proposed design. For
an explicitly written constructor, admit equality only when all its fields
are comparable; the empty field list is admissible. A general expression
requires all variants' fields to be comparable. Binding the explicit
constructor to a local name does not preserve the syntactic exception.
See [#1348](https://github.com/Okkama-lang/okkama/issues/1348).

After evaluating operands once in order, compare tags. Only matching tags
require field comparisons; a nullary variant requires none. A mismatched
tag may avoid comparing fields, but does not skip evaluation of either
operand. Both facts depend on the proposed rule, not on an optimizer.

**Local lemma.** The structured comparison in this fragment cannot invoke
equality on a noncomparable field after static admission. If tags mismatch
there are no comparisons. If they match, an explicit constructor permits
only its statically checked field set; for a general expression every
candidate matched tag's fields were checked. These cases exhaust the
fragment. The Python model has 30 eligible observations and 70 abstract
static exclusions across selected values, source forms and negation. The
logged read order in this model is an assumption encoded by the evaluator,
not evidence about side effects in a released compiler.

| Probe | Proposed checker | Exact 0.7.4 checker |
| --- | --- | --- |
| `x != Outcome.pending` | accept | accept |
| `x == Outcome.rejected("error")` | accept | accept |
| `x == Outcome.accepted(p)` with role field | reject | accept |
| `x == y` (two mixed-payload outcomes) | reject | accept |
| `x != saved`, where `saved` was bound to the nullary variant | reject | accept |
| direct `p == q` under role type | reject | accept |

In these six concrete programs, both Sparrow modes gave the same result
as each other. The 0/1 exits encode the actual Boolean result for one
chosen input, not compilation rejection. The test does not generalize
the result to every kind of role, recursive wrapper, generic operation,
or identity comparison. It documents a difference from an agreed
future design; do not advertise the design as a current guarantee.

Run `bash run.sh /path/to/official/okkama-0.7.4-linux-x86_64` with
Python 3 and GNU sha256sum. The runner validates both toolchain hashes
and checks, builds and runs the same independent specimens on both engines.
