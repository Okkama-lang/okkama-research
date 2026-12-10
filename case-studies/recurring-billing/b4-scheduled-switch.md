# B4: Schedule a plan change for the next renewal

Status: protocol before implementation; public exploratory case, not held-out.
Parent: recurring billing B3. The published B3 sources are not rewritten. Run
each language’s B3 baseline first and pin the source and toolchain. Go and Scala
are comparison arms only after independently passing the same B0–B3 controls.
Do not infer missing or failed results from another language’s outcome.

## Change request

A subscriber on an active plan may choose a different plan for the **next
renewal** instead of switching immediately. This does not prorate the current
cycle, alter previously issued invoices, or change the immediate-switch rule.

Add revision `b4`, with B3 configuration and policies otherwise unchanged.
Add the keyed write `schedule_switch(subscription_id, plan)`. Use the normal
write envelope and its replay/conflict rules, including cached rejections.
Fresh validation precedence:
`unknown_subscription`, `invalid_subscription_state` (not active),
`already_scheduled` (one pending switch, no replacement),
`unknown_plan`, `plan_not_yet_available` (on request day), `same_plan`.
The status snapshot schema stays unchanged. Success returns the current
subscription snapshot and one `plan_switch_scheduled` event with fields
`day`, `subscription_id`, `plan`, and `effective_day` (the current cycle’s
end). Scheduling neither consumes nor checks the immediate switch’s per-day
slot. An immediate switch leaves a pending scheduled switch unchanged.

At the boundary, seal the old cycle normally before doing anything else.
If renewal is allowed, consume the pending switch, resolve its target price
version on the **actual boundary day** (not the scheduling day, not the
`advance` target), and emit the ordinary `cycle_opened` event for that plan.
If cancellation or horizon ends service, discard the pending switch and emit
only the ordinary closure/end events. Cancelling and reactivating before that
boundary preserves the pending switch. No additional activation event.
The next renewal must not reuse the request. B0–B3 do not accept the new
operation; B4 with no scheduled changes preserves B3 observations.

## Required controls before interpreting diffs

- Schedule mid-cycle; read current plan, then renew. The old cycle has the
  same complete invoice (identity, lines, price version, amount, state) as
  the no-change B3 scenario. Previously sealed invoices are identical too.
- A price version becomes effective on the boundary; jump over it to a
  day with a later different version. Renewal uses the boundary-day version.
- A subsequent renewal must not reapply the schedule (switch away in the
  meantime to make this observable).
- Cover replay before and after renewal, conflict on same key, distinct-key
  second schedule, cached rejection, and validation precedence.
- Cover immediate switch in the same cycle, including the scheduling day;
  cancellation, cancellation followed by reactivation, and horizon closure.
- Pass all applicable prior public controls; use a neutral expected trace,
  compare full typed responses and invariant checks, not just totals.

## What gets compared

For each eligible before/after pair, list touched files/modules and changed
existing public contracts, then show exactly where scheduling, renewal, and
invoice invariants live. Separate domain changes from collection/library
affordances, wire and CLI glue, and tests. Count lexical tokens on reviewed
business-code spans with strings preserved and whitespace/comments ignored;
publish span boundaries, category rules, and counts together with the raw
diff. Treat these as structural observations, not proxies for maintainability.
Same acceptance tests per arm. Where possible record behavior before and
after one deliberately incorrect *business-rule* variant, with scope noted.
No elapsed-time benchmarking, no human studies, no cognitive-load estimate,
and no claims that agent assessments substitute for human evidence.
