# Billing evolution pilot: source-change measurement

Register the baseline SHA, exact one-rule change, source inclusion policy
and metrics before looking at variant edits. Preserve original Okkama
baseline. Admit only paired arms that pass both the original unaffected
controls and shared new behavioral/invariant tests. A baseline port costs
separate work and is not counted as implementing the change. Report a
missing/noncompliant arm, not a zero. Report no runtime or developer-load
outcomes.

## Evidence and measurement units

For each language publish two immutable endpoints, their role/module map,
before/after code links, and a per-file ledger. Record application path
mapping across revision folders (a stage directory change is not a source
rename). Do not silently pair different files: additions/removals are
explicit; an existing file physically moved is separately tagged as a
move, with original and destination paths. Distinguish actual language
module/package from directory and source file. For each actual public
contract mark changed/unchanged, link its declaration or wire schema and
identify downstream consumers recompiled or tested.

Use the prior G01 method as precedent: ignore comments and trivia, keep
literal payloads and operator spelling, count structural separators in the
primary result; show an optional secondary count dropping structural
separators. Pin upstream tokenizer/compiler version and the observed
lexical subset per language. Existing G01 regex is **not** a validated
Scala or Go lexer. Go semicolon insertion and Scala indentation tokens
are not innocuous whitespace: normalize only formatter-equivalent output
and verify behavior. Report scanner failures as unavailable, not partial
zeroes. Include representative literal/operator fixtures and a
format-only perturbation checked by the toolchain; it must yield no
measured changes in each admitted language.

Measure net token size and token insertions/removals separately in each
mapped file; replacements contribute both. Conservatively count added and
removed files in full. Freeze the diff algorithm, token kind/spelling
serialization and tie-breaker. Report token-touch churn as tool-defined:
reuse or moves may appear as deletion plus addition, not implementation
effort. Report changed-file counts in parallel; purely textual and
token-changing files are separate metrics. For each touched method,
record a stable symbol label and link source; name new or changed files
without claiming the whole file is one rule. Report tests impacted
(changed files; additions about behavior vs changes to accommodate an
interface); publish receipts and enumerate regressions instead of proxying
them by source edits.

## Classification and interpretation

Independently annotate old and new source scopes; reconcile classifications
for unchanged paired code. Assign each measured token to exactly one
primary category: domain model/rule/projection; application orchestration;
transport/serialization/CLI glue; test; generated/vendor; build/config;
mixed (with rationale). Report each category separately. Keep dependencies
out of handwritten source totals; list dependency changes separately.
Flag stdlib/API affordances as a secondary, non-additive attribution:
for example, an explicit traversal serving a domain operation remains
part of its primary category. Show concrete snippet pairs and explain
whether library or language caused the difference only where an
equivalent observed API or isolated follow-up supports it. Publish a
strict domain subtotal and a domain+mixed sensitivity bound; neither is
a count of rules. A classification ledger should pin source digests,
ranges, symbols, rationale and reviewer disagreements. Generated source
and shared oracle/fixtures do not count as candidate business code.

Do not compare raw LOC across languages or infer cognitive load, ease of
maintenance, or language-wide superiority from this pilot. Summarize
what actually changed to implement the selected requirement, what stayed
stable, and where the task exposed specific stdlib gaps. Use a task-level
table with columns for arm, behavior gate, changed modules, touched
public contracts, domain +/- tokens, mixed +/- tokens, and regressions.
