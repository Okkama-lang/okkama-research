# Primary run and manual tabulation — fixed procedure

Use the complete pinned Linux x86_64 0.7.4 toolchain. For each slot create a clean
scratch tree from the pinned baseline. F1 records exact source lists, commands,
input digests, patch hunks, and selected typed observer and comparator. Exact
inputs live in the appropriate sealed packet until the authorized release.
Set LC_ALL=C and TZ=UTC, clear inherited OKKAMA and SPARROW override variables
before running, and use the archive's binaries and stdlib. Record compiler and
runtime versions, the physical stdlib resolution and the pinned binary digests.
No elapsed time is recorded.

## Paired execution

Commands below use shell arrays; expand each source path as one argument. Run
each command in its own evidence step, capture unmodified stdout and stderr and
write its numeric exit code, even on failures. Save toolchain and patch digests,
full argv, fixture digest, source line/span mapping and the engine selection.

- **H2 positive controls:** for each immutable arm S/A use the same pinned
  control caller and declared source list. Run
  `"$OKKAMA" check "${files[@]}"`; on success run
  `"$OKKAMA" build "${files[@]}" -o "$spb"` and
  `"$SPARROW" check "$spb"`. Execute the same accepted SPB as
  `SPARROW_CORE_INTERPRET=0 "$SPARROW" run "$spb" < "$input"` for JIT, then
  `SPARROW_CORE_INTERPRET=1 "$SPARROW" run "$spb" < "$input"` for interpreter.
  The recorder validates each required observation. Failed or missing required
  control makes the pair unmeasured. A phase-mismatched public arm cannot
  replace a failed control.
- **H2 paired variants:** replace only the approved caller span with the
  frozen variant, both arms as specified. Repeat source check separately. A
  checker rejection terminates that typed variant's executable path: retain
  its exit and diagnostic, and record build, verify and engine cells as not
  run. It is targeted only if exact operation/span and diagnostic *class*
  match the evaluator rubric. A warning is not an exclusion. On accepted
  source use the same build, verifier and two engine commands as the controls.
  Where required, run the independently specified ingress/reference control
  even if the typed variant was statically excluded; never run a rejected
  executable or use its absence as a recorded domain result.
- **H3:** for each cap/projection baseline, verify all five frozen consumer
  files and declared contracts. Apply the original F1 producer patch in a new
  tree and verify every frozen client's hash again before using the identical
  source list and same check/build/verify/two-engine sequence. For the wire
  input and matching fixture run the pinned
  `python3 tooling/payment/payment_compare.py compare "$fixture" "$stdout" --stage baseline --candidate-exit "$exit"`.
  Compare exact declared typed observations separately. A failing amended source
  or an API breach does not become zero client edits. Preserve the first
  submission; any equally offered permitted remediation gets distinct
  artifacts and separate semantic client, API and composition edit counts.

Normalize by the pinned protocol: JSON must be strict and typed, with no
duplicate keys or required identifiers. Only the documented summaries set is
unordered. Keep raw typed and marker streams separate and compare exact values,
order and multiplicity where the slot requires them, recording the matches
and mismatches keyed by named observation. Keep source diagnostics separate
from runtime markers. The rubric reviewer binds every interpreted reason to
its actual evidence digest; a formatted message or stderr line alone cannot
prove a state transition or external write.

## Deterministic manual table

Print rows in fixed order h2-01…h2-06, h3-01…h3-03, no substitutions. Each row
carries phase, eligibility, control evidence, first evidence per arm and
engine, reason and any permitted infrastructure retry. Mark unavailable values
null and give the predeclared reason; do not exclude the slot from inventory.
Do not pool engines: report reproducible divergence without a uniform verdict.

- H2: first gate on both positive controls, anchor and observed evidence. In
  eligible pairs classify each arm's actual checker/runtime stage. Targeted
  S-only rejection versus A accepted-wrong is prevention; S-only targeted
  versus correct dynamic A refusal is earlier detection. Record reverse
  cases symmetrically. Same-stage equivalent correct behavior is parity; both
  accepted-wrong is shared failure. Distinguish wrong-reason rejection,
  configured lint, and unmeasured cases rather than granting prevention credit.
- H3: full frozen-client compatibility only when unchanged clients check,
  build and preserve all declared observations under the representation
  change. Both unchanged and correct is parity; retain asymmetry and
  separately reviewed remediation/edit evidence. An alternate producer-only
  solution counts if within scope. Do not infer a client edit was necessary
  from absence of a working submission. Keep incomplete and invalid distinct.

A second reviewer independently checks all nine rows against the exact
F0/F1 source and evidence digests and re-tallies dispositions (by track,
different stages, parity, reverse, shared failure, missing). Preserve
disagreement with reason instead of resolving toward a desired conclusion.
Publish both planned and eligible/observed denominators; the maximum is six
H2 pairs and three H3 pairs, not eighteen engine readings.
