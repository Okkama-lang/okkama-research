# R16 / #1387 — Human comprehension and maintenance study

**Design draft only.** No contact, recruitment, data collection, or execution until
the owner approves scope, recruitment copy, privacy plan and resources and an
appropriate ethics/privacy reviewer approves the applicable process. This
study does not use or reveal the sealed payment-pilot packets. Here "A" means
successor-based transitions and "B" means ordinary immutable actions in
**the same Okkama toolchain**, not Okkama versus another language.

## Question and bounds

For backend developers new to Okkama who complete a common orientation,
does exposing one state-transition obligation through successors rather than
ordinary immutable actions change (1) correct understanding of unfamiliar
code and (2) delivery of a correct maintenance change within a fixed window?
Both conditions retain equivalent API access, immutable snapshot semantics,
tests, naming policy and domain guards. Unavoidable syntax, diagnostics and
tool feedback are part of the treatment, not separately attributable mediators.
Report any common compiler checks and exact differing guarantees by reference
to a **separate compiler audit**, not by participant outcomes.

H1-style language exclusion is an outcome of an exact program/compiler
observation, not a population defect rate. Some participants may encounter
more diagnostic feedback in one arm because an early check works; others may
never attempt that expression. Do not mix (a) documented/executably verified
compiler exclusions, (b) observed *final submissions* with objective defects on
this task, or (c) incidence of mistakes in developer workflows. Without an
independent denominator of attempted edits, this study does not estimate (c).

## Assignment and tasks

- Two matched, synthetic backend forms X/Y (proposed: reservation and
  subscription lifecycle). Each has the same number of observable states,
  transition branches, success/failure boundaries and immutable snapshots.
  Use different vocabulary and situations so solving X does not reveal Y.
  An independent task reviewer not involved in the language comparison
  maps the task rubrics onto the same conceptual difficulty levels before
  exposure. Two reviewers not told the favored arm review equivalent scopes.
- Randomized, counterbalanced two-period study. Each participant uses both
  feature conditions and each domain once. Randomize **participant** to
  one of four sequences, stratified by prior typed-language experience
  (fixed low/high split established from screening in the prereg), with an
  independently generated blocked sequence:
 
  | Sequence | Period 1 | Period 2 |
  | --- | --- | --- |
  | 1 | A/X | B/Y |
  | 2 | B/X | A/Y |
  | 3 | A/Y | B/X |
  | 4 | B/Y | A/X |

  Hide allocation until tutorial eligibility and consent are logged. Freeze
  allocation algorithm/file hash, keeping future assignments inaccessible
  to staff running recruitment. Avoid revealing previous correct answers;
  use a break and fresh task workspace, not a claim that learning washes out.
  First-period, between-participant comparison is a prespecified carryover
  sensitivity. Do not test for carryover and switch the primary analysis
  according to the test result.
- Each period starts with a read-only comprehension exercise (**12 minutes**):
  eight fixed close-ended questions with balanced state, data-flow, historical
  snapshot and error/invariant categories. No compiler execution here; equal
  reference docs and code navigation are allowed. No answer feedback. Then
  give the same-size maintenance task (**25 minutes**): add or modify a rule
  across one existing transition boundary, preserve old behaviors and update
  the change-facing interface only when the neutral spec calls for it.
  Compiler, local IDE and public tests allowed; unseen acceptance cases are
  run only afterward. Save the final snapshot at submission or deadline.
- Establish baseline output equivalence and match task-form requirements,
  module boundaries, starting tests, navigation support and documentation.
  Do not force identical line counts or awkward code; use independent idiom
  review and record unavoidable implementation differences. Run all four
  conditions in instrumentation and practice fixtures, then pilot for floor,
  ceiling, missing-answer rates and wrong-domain vocabulary before locking
  the main forms. Exclude public or recognizable pilot tasks and former
  participants from the main cohort. A study-specific held-out test oracle
  is produced from the public neutral task spec by someone not writing the
  variants, not from either implementation's output. Judge each arm by
  equivalent input/output and invariant criteria.

## Participants, familiarity and standardized tools

Recruit adults with at least one year of professional programming or
demonstrably equivalent practical backend experience, ability to read the
study language and no substantive prior Okkama work or exposure to these tasks.
Do not recruit employees/students dependent on the experimenter for evaluation;
project authors, prior form reviewers/pilot participants and exposed candidates
are ineligible for the main study. Record experience in predefined bands for
typed languages, immutable programming, domain familiarity and tools. Prior
experience is a covariate and scope limitation, not a measurement of competence.

Each participant receives the same orientation time, an unrelated practice
domain covering both styles, a pinned quick reference and a short neutral
criterion quiz before randomization. Allow one repeat under written rules;
record screening/quiz failures and explain that results apply to the eligible
trained cohort, not all novices. Counterbalance the order of the style examples
within randomization blocks if feasible; otherwise hold orientation order fixed
and report it. Same compiler, flags, editor build, screen/UI defaults and docs
for both conditions; disclose accessibility exceptions, always permit needed
accommodations under prespecified policy.

**No AI assistance in this first study.** Use a controlled disposable workspace,
disable editor AI extensions/external tools, and provide equal local docs,
examples and search. No invasive monitoring of personal devices, private account
access, webcam/screen capture or keystroke logging. State allowed aids, accept
participant self-report of deviations without penalty, and report deviation
policy and sensitivity analysis. Human-only and AI-assisted work would
require separately allocated cohorts and protocols; do not infer one from the
other. A Java/Go/Scala/Rust comparison would require a separately preregistered
design with explicit familiarity targets and matched idiomatic baselines.

## Endpoints and analysis to preregister

**Two main-study co-primary estimands, declared now as provisional choices
before the pilot:** mean within-person difference A minus B in quiz points
(0–8) and percentage-point difference in the probability of a *correct
submission by the deadline* (all specified requirements and no regression on
the fixed acceptance suite). Score unanswered quiz questions as incorrect
if the session reached the time cap; do not confuse withdrawal or a technical
incident with an observed unanswered item. A submitted unbuildable artifact
fails maintenance and is a distinct category, not a runtime defect. Neither
faster failure nor finishing fewer tasks constitutes improvement.

- One quiz item (1/8) and 15 percentage points correct delivery are proposed
  smallest practically important effects, not expected effects. Check with
  neutral domain reviewers before locking the main study, not after seeing
  the directional estimates. Report estimates in original units and interval
  bounds. For inferential claims on either of the two outcomes use two-sided
  familywise 0.05 via 97.5% intervals (Bonferroni), alongside ordinary 95%
  estimates clearly labelled as descriptive. Distinguish reliable nonzero
  differences, effects that exceed the practical threshold, and unknowns;
  absence of evidence is not equivalence. If claiming improvement on *both*,
  both endpoints must pass the stated directional adequacy criteria.
- Proposed analysis: participant-fixed-effect regression with condition,
  task form and period fixed, calibrated randomization inference respecting
  sequence blocks and counterbalance, or participant/sequence-block-resampling
  intervals as justified in a frozen simulation. Use probability-point scale
  for binary maintenance (linear probability contrast, with predicted values
  outside the range not interpreted individually). Exact interval/test
  algorithm and handling of incomplete blocks must be fixed before main
  assignments. Treat participants rather than questions/tests as independent
  units. Prespecified sensitivities: first-period result and condition×period
  descriptive estimates; major experience imbalance, protocol deviations and
  outcome-specific missingness. No post-hoc subgroup success claims.
- Secondary/exploratory endpoints: predeclared distinct final invariant or
  regression failures among runnable submissions (show all denominator stages);
  schedule-known timeout, build failure, within-window correct delivery, and
  voluntarily reported workload. Time can be shown at cap, but comparing only
  successful completers is descriptive with selection bias; no general speed
  claim. Assess scorer agreement on requirement/rubric anomalies with two
  reviewers and a predeclared tie-breaker; pseudonymize arm IDs in tabulation
  until exclusions/analysis freeze, acknowledging source and some diagnostics
  can expose condition.

### Feasibility/effect-size pilot, not a success test

Propose a separate consented pilot of **16 adults**, four per sequence, with
no stopping for promising results. Its role is tool/task calibration, within-
person score variance and binary-pair discordance, completion/attrition and
initial interval width. Give descriptive paired differences with 95% intervals,
floor/ceiling and period/form differences; neither p-values nor favorable point
effects set study success. Predefine go/no-go for logistics: ≥85% reach a valid
end-of-window record in each condition; no unresolved reproducibility or privacy
fault; neither form shows >30% of pilot scores at floor or ceiling; observed
failures independently checked for oracle/tooling issues. Report uncertainty
and difficulty mismatch; a failed gate means revise and re-pilot with fresh
people. These are engineering feasibility thresholds, not statistical guarantees.

For main-study sizing, simulate the locked balanced design using conservative
variance and discordance ranges anchored to pilot estimates and their
uncertainty, sensible form/period effects, 10–20% attrition and *prespecified
practical differences*, not pilot directional effects. Document random seed,
assumptions, chosen target (at least 80% simulated power on each main endpoint
at adjusted alpha, plus joint power, or a separately prespecified precision
rule), exact fixed enrollment count and resource cap before recruitment.
If achievable n is inadequate, retain feasibility status rather than label
an underpowered result confirmatory. Pilot data stay separate.

## Consent, privacy, recording and disposition

1. **Before approaching anyone**, get permission for recruiting channels,
   eligibility language, contacts, compensation, schedule, funding,
   investigator responsibilities, accessibility and privacy/ethics review.
   Prepare a screening notice and consent form explaining voluntary study,
   data purposes, randomization, AI policy, what is collected, who can see it,
   risks, compensation (not based on performance) and how to withdraw.
   Avoid authority pressure and commercial claims; compensation and opt-outs
   are noncoercive. Provide a real contact separate from recruiters for questions
   or concerns. Never involve minors under this draft. Review cross-border
   hosting and processing rules with the responsible institutional reviewer.
2. Collect consent and compensation records apart from outcomes; keep only
   random participant IDs in results, bands instead of names/employers/exact
   years, and relative durations, not precise dates or IP history in exports.
   Store identity links encrypted with tightly limited access separate from
   results. Record only task artifacts, diagnostic categories and structured
   events needed for endpoints; redact personal text/paths and never collect
   participants' own code, profiles, credentials, private repos, audiovisual
   data or content unrelated to tasks. No participant data goes to external
   AI services. Propose a short, explicit retention plan for reviewer approval:
   unneeded screen-out contact records removed at recruitment close, link key
   destroyed after a disclosed withdrawal period before irreversible aggregation
   (e.g. 30 days after last session), restricted raw study data deleted after
   12 months unless approved otherwise, mandatory institutional retention
   exceptions disclosed. Respect withdrawals within the stated window and
   disclose inability to recall irreversibly anonymized releases.
3. Public preregistered dispositions: every participant flows through screened,
   eligible, consented, randomized, started, reached deadline, valid outcome,
   withdrawn, technical failure and policy-deviation counts by sequence.
   Withdrawal = no participant-level release, no adverse inference. Genuine
   technical outage = missing affected endpoint, with at most one clean retry
   on a pre-reserved alternate, no answer feedback, original disposition
   retained; define the exact trigger before randomization. Timed-out
   maintenance is observed failure, not an exclusion. Major rule deviations
   retained in assigned analysis when usable/consented, flagged in per-protocol
   sensitivity; exclude only against frozen objective criteria, never on a weak
   score. Report complete-pair analysis plus missingness by sequence/reason,
   and sensitivity bounds (quiz 0–8, maintenance fail/pass) for the enrolled
   estimands. Do not claim identified outcomes for withdrawn/missing records
   or impute them as failures. No ad hoc recruitment top-ups driven by results.
4. Release study materials, seeded allocation **algorithm** (not identity links
   or data revealing participant order), exact toolchain/container versions,
   rubrics, aggregate motion/score distributions, approved anonymized records
   only if disclosure-risk review permits, and analysis scripts with synthetic
   reconstruction fixtures. Use small-cell suppression or restricted controlled
   access where data can be reidentified; source edits/free text require separate
   optional consent and manual redaction, otherwise not public. Distinguish
   educational reproducibility from publication of participant-level raw data.
   Archive protocol deviations, oracle changes, and all favorable/null/adverse
   results with uncertainty and independent review, including if feasibility fails.

## Interpretation and approvals

Supports case-bounded, causal claims only for the randomized treatment package,
eligible participants, selected forms and timing/tool restrictions, conditional
on the assumptions and data limitations. It does **not** establish developer
defect frequency in practice, broad productivity/maintainability, long-term
learning, syntax-only superiority, effects with AI, or Okkama superiority versus
other languages. Do not equate compiler diagnostics with actual mistakes or
predict general defect rates from aggregate acceptance tests. Report selected
tasks, abstraction differences, novelty, carryover, familiarity, resource
constraints, author preference, measurement limits and privacy restrictions.

Design references: [ACM SIGPLAN empirical evaluation guidelines](https://sigplan-pages.sigplan.hosting.acm.org/Resources/EmpiricalEvaluation/),
[ACM SIGSOFT experiments standard](https://github.com/acmsigsoft/EmpiricalStandards/blob/master/docs/standards/Experiments.md),
and [CONSORT randomized crossover extension](https://www.bmj.com/content/366/bmj.l4378)
for sequence, carryover and within-person reporting principles, not as a claim
that this software experiment is clinical research.
