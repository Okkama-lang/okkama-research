# Recurring billing evolution: synthetic flagship specification

**Development draft v2 for neutral contract review.** This is a separate public-development case design for
[Okkama Research & Evidence](https://github.com/Okkama-lang/okkama/issues/1369),
not a payment-pilot holdout, an implementation, or an empirical result. A separate AI reviewer checked the schema and reproduced the T5 trace by hand; no independent executable oracle yet.

## Unit, time, arithmetic and ordering

- A single synthetic currency; integer minor units, including prices and
  invoices. Price range 1–1,000,000,000. Arithmetic must safely hold
  30 × that price; no binary floating point. No exchange rates or taxes.
- The clock is an explicit integer UTC epoch-day offset from 2027-01-01,
  inclusive range 0–10,000. Creation requires start + 35 ≤ 10,000 with
  trial, or start + 30 ≤ 10,000 without trial; otherwise return
  `horizon_exceeded`. A renewal cycle must end by 10,000; otherwise the closing cycle is still
  billed and service ends at its boundary (`horizon`). Malformed or out-of-range input
  numbers fail ingress. Clock steps are independent of wall time.
- Fixed 30-day cycles, not calendar months. An interval [a,b) includes day a
  and excludes b. A trial lasts five days. Day order within one trace is
  sequential; requests are not concurrent.
- Endpoint `advance(day)` may jump forward or equal current day, never
  backwards. Process all due internal boundaries in increasing
  (day, subscription_id) order before acknowledging advancement. Trial
  conversion and period close happen exactly at the boundary, even when
  skipped over by advance. Ties across subscriptions compare ASCII ID; within
  one subscription close/issue precedes possible renewal. Reads and other
  writes use the current day after advance. No background work or simulated
  payment decision runs inside advance. Starting at a boundary starts a
  new trial or period, never alters a preceding one.

## State model and operations

Subscriptions have unique, non-reusable IDs and states **trial**, **active**
and **ended**; pending cancellation is a flag, not a second primary state.
Creation chooses a valid plan and opt-in for trial (otherwise billable
immediately). Trials grant service before charging; cancellation before
conversion ends at the scheduled conversion boundary without an invoice.
Active cancellation stops renewal at the next boundary but still invoices
service through the end of the current cycle. Reactivation before the
boundary clears a pending cancellation; after ending it returns a state
error, and restarting service requires a new subscription ID. A repeated
cancel of an already-pending subscription, or reactivation without pending
cancellation, is a domain error. Payment failure does not alter service
state in this case; invoice collection may continue after service ends.

Exactly one sealed invoice per closed billable cycle, in arrears. Identity is
the structured pair (subscription_id, cycle_start_day); never use a generated
sequence, current price, or command id as identity. No invoices for a trial.
An invoice has immutable interval, lines, pricing-policy identifier, and
amount. Status is separate: **collectible**, **paid**, or **exhausted**.
A positive-money invoice is collectible at issuance, with first attempt due
on that day. A fully paid invoice can never accept another collection attempt.
No partial payments. Each accepted attempt appends one outcome (ordinal,
attempt day, success/failure, and next due day if any). Invoice amounts do
not change during collection. Collection decisions are supplied simulation
inputs; "success" causes no external effects. Attempts before due, on unknown
invoices or on terminal invoices fail without an attempt record.

Every update carries a unique step label (correlation only) and a caller
retry key. The identity of a request is (client_id, key), independent of
step label. Look up the typed operation plus its full explicit arguments
before any domain check. The replay fingerprint never includes the implicit
clock, derived price, or current state. Exact replay returns cached original domain result
even after conditions change; do not re-execute, change time, reschedule,
record another attempt, or post another invoice. A different payload at the
same identity returns key_conflict without replacing the cached result.
Cache business rejections as well as successes; reject malformed messages
before caching. Step labels are always echoed from the current input. For
operations on an existing ID check unknown ID, terminal state, then
operation-specific constraints (e.g. due time or allowed switch day);
start validates duplicate ID before plan lookup, and switch verifies
allowed change day before plan lookup. Invalid commands do not perform
mutations except storing their idempotent result. Reads are not keyed.
Compound conditions are evaluated in the order shown:

| Operation | Domain errors after the replay/key check (first applicable wins) |
| --- | --- |
| advance | `time_regression` |
| start | `duplicate_subscription`, `unknown_plan`, `plan_not_yet_available`, `horizon_exceeded` |
| cancel | `unknown_subscription`, `invalid_subscription_state` (ended), `already_pending` |
| reactivate | `unknown_subscription`, `invalid_subscription_state` (ended), `nothing_pending` |
| switch | `unknown_subscription`, `invalid_subscription_state` (not active), `invalid_change_day` (B0), `already_switched_today`, `unknown_plan`, `plan_not_yet_available`, `same_plan` |
| attempt | `unknown_invoice`, `terminal_invoice`, `not_due`, `already_attempted_today` |
| reads | `not_found` |

An accepted switch or attempt alone consumes its per-day slot; a rejected
request is not a switch/attempt. Under the bundled policies the last attempt
error is defensive: schedules already exclude a second eligible attempt
on one day. Pending cancellation does not prevent service or plan switching
before its boundary.

## Baseline and controlled requirement changes

Run each branch from the declared parent to separate effects; also run a
combined trace once branches are equivalent. Unknown operations in prior
versions are explicitly marked inapplicable, not silently mapped.

| Revision | Change from parent | Observable contract |
| --- | --- | --- |
| B0 | Flat price, catalog v1; change plan only on the cycle opening day (active only, one change per day, no same-plan switches); single collection attempt | Invoice one full 30-day line for the segment as settled at opening day; a permitted opening-day switch replaces the initial segment. First failure immediately exhausts. |
| B1 (B0) | Immediate plan changes during active cycle | One switch per day, only on interior days or cycle opening day. Existing lines stop at switch day and new plan accrual starts that day. On opening day replace the initial segment without a zero-length line. Without switch B0 answers are unchanged. Trial/ended switches are rejected. |
| B2 (B1) | Retry backoff and eligible collection policy | Preset Retry3: on failure of #1 next due = actual failure day + 1; on failure of #2 due = actual failure day + 2; failure of #3 exhausts. A due day outside the supported horizon exhausts on that failure. Attempts may be made late, no prior hidden attempts, at most one accepted attempt per invoice per day. Success cancels any future due. |
| B3 (B2) | Catalog with effective versions and historical pricing | Select the latest version effective at (plan, day) when a paid cycle begins (including trial conversion) or a switch occurs. A cycle already in progress keeps each segment’s original version and price even if catalog changes. Renewal uses the active plan’s fresh version. Re-reading, replay or retry never reprices a sealed invoice. |

Catalog entries are immutable experiment configuration, not update operations.
Each named plan has at least one price version. Version IDs and effective days
are unique within a plan. The greatest effective day ≤ selection day wins;
the new version is valid starting on its effective day. B0–B2 require exactly
one version, effective day 0, per plan. B3 permits the first version to be in
the future. An absent plan is `unknown_plan`; a named plan with no effective
version yet is `plan_not_yet_available` at start or switch. Both checks use
the current logical day. A trial requires its plan to be available when
created but does **not** quote or lock a price: conversion selects the version
effective on the actual conversion day, even when processed in a later jump.
An active cycle similarly selects at its actual opening boundary, not the
advance target. Once first available, a plan always has an effective version
(no withdrawal or gaps). Preserve old revisions for existing segments and
invoices. No switching to the same plan under a new price version.

An opening-day switch replaces the initial zero-elapsed accrual segment in
all revisions. Subsequent switches of that day fail; a failed same-plan check
does not consume the opening-day slot. On interior days, B1+ creates a new
positive-length segment and B0 rejects. At a closure boundary `advance` seals
the elapsed old cycle before a new switch may touch the new one. The invoice
does not use a previous catalog price, initial pre-switch segment, or a later
replacement unless that price actually covered billed service.

Segment numerator is `price * (end-start)` with a common denominator 30.
Rounding is once per invoice, nearest half up: for nonnegative total
`N = sum(numerators)`, amount = `floor((N+15)/30)`. A line exposes its
start/end, plan, version, integer unit price and exact numerator; do not
publish independently rounded line amounts that disagree with invoice totals.
Since all prices positive and service covers 30 days, amount is at least 1.
Total segment lengths always equal 30. Cancellation is at period boundary
only, hence does not induce a partial-cycle credit.

## Observable interface

[Canonical messages and public records](schema.md) are normative with this
document. Public ordering is semantic: subscription IDs are compared by
ASCII byte order, invoice lists by cycle start, lines by segment start,
attempts by ordinal, and boundary events as defined there. Compare typed
values, not JSON field order/whitespace. A replay returns the original
receipt with only the current step echoed and causes no new effects; use
public read-back and the response stream to distinguish a replay from a
second application. An ended snapshot records the **exclusive service
boundary** `service_end_day_exclusive`; the last included service day is one less.
At a boundary where both cancellation and absence of room for renewal
apply, `cancelled` takes priority over `horizon`.

Candidate comparison must assert no gaps, not just totals: no duplicate
or missing invoices, no zero-length or cyclic segments, no lost catalog
revision, no double processing by key, no premature or excess attempt.
Read views may be internally recomputed or stored, but exact values,
ordering, access and snapshot semantics are fixed.

## Policy/role substitution probe

After B2 supports all traces, expose a narrow pure collection-policy
boundary: `after_failure(ordinal, actual_day) -> exhausted | next_due(day)`.
The invoice engine, not the policy, owns attempts, idempotency, terminal
checks and persistence of decision outputs. Enforce that a scheduled day is
strictly after actual day and within range; no candidate policy may read
global time, mutate state, or see storage. Replace Retry3 with Retry2
(`next_due = actual_day + 1` after #1, then exhaust), changing policy and
fixtures by selection at the composition boundary only. Keep the executable
baseline with Retry3 and compare old acceptance outputs. Include late
attempts, success paths and replay after exhaustion; unit-test that replay
does not invoke the policy twice using a test-only counter shared in design,
not part of public protocol. A specific implementation need not use that
counter in production. In B2/B3, invoke the policy exactly once for every
fresh, eligible failure, including final allowed ordinals and failures
whose proposed due is outside the horizon; never invoke it on success,
replay, rejected requests, or time advance. The policy's exhausted result
is valid on its final ordinal. Configuration selects the retry policy for an entire
run; no policy migration/hot swap during a trace. If a probe implementation
reports an out-of-range or not-later day, the engine treats it as exhausted
and records no due day; the bundled policies never return a not-later day.

Compare the Okkama role with a fair idiomatic Java interface (or function),
Rust trait/function, Scala trait/function, Go interface/function; allow
static or runtime dispatch where equivalent, record chosen binding and
observe substitution through typed clients. Contract tests and trace output
must be the same. Candidate authors may not replace the ordinary comparator
with an intentionally overcoupled implementation. Record edits to policy,
engine, API, eligible consumer modules, and composition separately, and
classify compile-time versus runtime observations. Zero engine/client edits
in both arms is parity. The probe does not estimate maintainability,
human comprehension, or dispatch costs.

## Scope, dependencies and acceptance

Separate B0 adoption, B1 arithmetic, B2 behavioral extension and B3 price
provenance into reproducible commits. This draft and its handwritten traces
need neutral specification and oracle review first, then independent
reference generation (different author from candidate arms), emulator
self-checks, pinned equivalent adapters on all five languages, positive and
negative conformance, and immutable run records. Record stage-specific
invalid or partial results. The evolution contrasts lock public observations,
preselect unchanged consumers and compare targeted patches before scoring.
Publish all outcomes with reviewed claims and scripts; never promote the
public sample below into held-out evidence. Independence of AI workstreams
is not external human review. See [trace walkthrough](traces.md) and [full B0 golden](fixtures/t5-opening-replay.json).

Excluded: real payment providers, real user data, settlement/tax rules,
credits/wallets, billing notices, security/auth, timezone/DST/calendar
months, service deletion, asynchronous queues, concurrency, failures of
storage, and retry-dependent access gating. The aim is observable state
evolution and component substitution under a transparent fixed contract.
