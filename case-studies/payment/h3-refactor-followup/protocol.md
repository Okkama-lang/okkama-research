# H3R · strict public-surface refactors

Status: public exploratory follow-up to the December 10 H3 study. It does not
replace either original nonqualifying outcome, use the sealed cases, or add
observations retroactively to that study. No timing or participants.

## Question
Can two separately implemented forms of observation keep consumers unchanged
under concrete representation changes? The first arm uses a named cap;
the comparison uses a deliberately designed immutable projection rather than
representation-shaped getters. Compare each arm to its own frozen interface,
not nominal identities across arms. Pair observations on the same fixture.

## Cases
- **H3R-01:** replace a stored captured amount with private constituent
  amounts that compute the same observed total. Preserve creation, zero
  and non-zero values, the G01 partial-capture refusal, separate payments,
  exact replay, and old snapshot behavior.
- **H3R-02:** replace sequential history lookup with a private representation
  indexed by a private ordinal or grouped without collapsing repeated keys.
  Preserve ordering, missing lookups, key scope, multiplicity, and replay
  behavior where the baseline supports it. Use an independently
  authored case so the same change is not counted twice.

Record any change of fixture domain explicitly. A case without the promised
representation change or sufficient baseline observations is ineligible.

## Strict gates (for both arms independently)
1. Pin toolchain, original library, unchanged consumer bytes, public API ledger,
   and expected typed/ordered results before interpreting the variants. Record
   visibly if a fixture was authored while the method was being drafted.
2. Freeze module exports and declarations, visible constructors (including
   parameter name/order/type), public action and role signatures, cap names and
   properties, return types, public aliases and imports. Compare with an explicit
   source inventory reviewed against the module; a passing client alone cannot
   detect new exports. A new top-level declaration is ineligible unless proven
   non-exported by language rules and a separate downstream compile probe.
   Prefer hidden methods and private fields over new module declarations.
3. Compile the *same* separately located client against B0 and B1 with the
   stock compiler. Compare its source hash, actual resolved library path, full
   output and allowed exits. Assert distinct representation in B1, even if
   source optimization or equals would make some values indistinguishable.
4. Verify the unused surface too: a typed client exercises constructors,
   a behavioral action, and the observation mechanism. An external module
   must not directly access the renamed or newly introduced private detail;
   capture a relevant compile-time diagnostic. A wrong module, syntax failure,
   or unrelated type error does not prove the boundary.
5. Compare behavior with equivalent inputs, meaningful positive and boundary
   results, and declared oracle. Verify Sparrow JIT and interpreter separately;
   agreement does not double the sample. Preserve output from invalid variants
   and don't fix failures silently. Only label strict parity if both qualify.

Summarize forced consumer edits, private-surface edits, and explicit added or
removed public declarations. A passing pair shows strict compatibility for a
case, not that all caps refactors preserve representation or that one arm is
easier to understand. Existing differences in snapshot retention/identity are
not automatically erased by a matching observable scenario.
