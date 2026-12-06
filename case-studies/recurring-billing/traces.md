# Hand-derived recurring billing traces

Development controls, not evidence, independent-oracle output or scored
holdouts. Each trace starts from day 0 and an empty ledger. All updates use
client `c` and a fresh retry key unless explicitly replayed. A different
step label is always used. For compactness tables list selected expected
fields, not complete wire fixtures. `I(s,d)` is the pair (subscription s,
start day d). All plan revisions start day 0 except Plus p2, effective 40.

| Plan | Revision | Price |
| --- | --- | ---: |
| basic | b1 | 1001 |
| plus | p1 | 2002 |
| plus | p2 (B3 onward) | 2401 |

## T0: B0 boundary, billing and immutable invoice

| Step | Command | Expected result / observation |
| --- | --- | --- |
| 1 | start(s, basic, trial=true) | trial [0,5); no invoice |
| 2 | advance(4) | still trial; no invoice |
| 3 | advance(5) | active [5,35); no invoice |
| 4 | advance(20) | current day 20; no boundary crossed |
| 5 | switch(s, plus) | invalid_change_day; active basic unchanged |
| 6 | advance(35), key close | I(s,5) issued at 35, b1 [5,35), numerator 30030, amount 1001; next active cycle [35,65) |
| 7 | replay advance(35), key close | cached result; I(s,5) still unique; no extra boundary |
| 8 | attempt(I(s,5), failure), key first | accepted #1 at 35; exhausted, no next due |
| 9 | replay attempt(I(s,5), failure), key first | cached acceptance; history length 1; still exhausted |
| 10 | attempt(I(s,5), success), reuse first | key_conflict outranks terminal-state error; no change |
| 11 | attempt(I(s,5), success), fresh key | terminal_invoice; no change |

## T1: B1–B3 proration, old answers where unaffected

Reuse T0 only through invoice issuance and change step 5 to an accepted switch. B2/B3 attempt outcomes are governed by the selected retry policy; do not inherit the T0 retry tail. I(s,5) has b1 [5,20) and p1
[20,35). Numerators are 15015 and 30030; aggregate 45045 / 30 = 1501.5,
so amount is 1502. No zero-length line. The unchanged post-35 plan is Plus.
Complement with (a) no switch (entire amount 1001), (b) switch at day 5
(only p1 line [5,35), amount 2002), (c) switch twice on day 20 (second
fresh switch is invalid and does not change first switch or history).

## T2: B2 late retry, exact failure replay and policy substitution

First issue I(s,5) on day 35; this trace can use unswitched Basic at 1001.

| Step | Command | Retry3 (expected) | Retry2 substitution |
| --- | --- | --- | --- |
| 1 | attempt(failure), key first, day 35 | #1, collectible due 36 | same |
| 2 | attempt(success), key early, day 35 | not_due, history length 1 | same |
| 3 | advance(38) | no implicit attempts; due still 36 | same |
| 4 | replay step 2 with key early | cached not_due even though now eligible | same |
| 5 | attempt(failure), key second, day 38 | #2, collectible due 40, not 38 | #2, exhausted |
| 6 | replay step 5 with key second | cached acceptance; no third attempt, no policy call | same |
| 7 | advance(40), attempt(success), fresh key | #3 paid on 40, exact original amount | terminal_invoice; remains exhausted with 2 attempts |
| 8 | attempt(success), fresh key | terminal_invoice; paid history still 3 | terminal_invoice; history still 2 |

Additional Retry3 control: schedule #3 as above then fail it once, must
exhaust. Additional early-success control for both policies: success of #1
marks paid and leaves no due. Policy injection changes only configured arm;
default Retry3 reproduces exact prior stream with same inputs.

## T3: B3 historical rate provenance, reactivation and jump

Use the switched path T1. Day 35 invoice stays at 1502, segments b1/p1.
At day 35 subscription opens [35,65), selects p1. Advance directly to day
65: I(s,35) has only p1 and amount 2002 (p2 effective day 40 did not
reprice open period); renewal [65,95) starts p2. A cancel requested day
66 is pending; reactivate day 67 clears flag; advancing to day 95 issues
I(s,65) with p2 and amount 2401 and starts [95,125) with p2. Cancel again
day 96; advance to 125 issues I(s,95) for 2401 and leaves ended with
no further cycle. Read all four invoices ordered by starts 5,35,65,95.
On replaying original close key after day 125, historical response is
returned but the simulated clock remains 125 and all invoices unchanged.
A subsequent fresh reactivation is rejected. Further advance emits no
invoices for s. Existing unpaid invoices may be collected after service ends.

## T4: trial cancellation, same-day ordering and catch-up

1. On day 0 start trial for subscriptions z and a in that order. On day
   2 request cancel z; renewals for a unaffected. At day 5 z ends with
   no invoice, a enters first cycle. Under replay of cancel after day 5
   z stays ended and no new events occur.
2. On day 5 start another billable subscription b. Advance directly to
   day 95 with neither a nor b cancelling. The due issues occur at
   (35,a),(35,b),(65,a),(65,b),(95,a),(95,b); invoice IDs use cycle starts
   5,35,65 respectively. Current cycles start 95. Same-day processing
   and ordering are independent of creation/insertion order. No attempt is
   recorded merely by a jump.
3. Re-run the same golden outputs with smaller advance steps, comparing
   final state/event sequence (not the grouped advance receipts). Old
   requests with fresh lower `advance` keys fail time_regression; exact
   old-key replay remains accepted and cannot rewind.

## Future independent checks

Require independent calculation of each expected total, a separate state
table, and metamorphic invariants: jump vs segmented advances, replay vs
single application, identical streams across transport parsers, and changes
in catalog only after next selection. Validate the reference against
deliberate wrong-but-plausible variants: round each line before aggregation,
reprice historical invoice at retry, reschedule from old due instead of actual
attempt day, make retries on advance, omit failed request caching, or lose
tie order. Include a rounding trap: three distinct 10-day plan segments
priced 1 minor unit each total 1 when rounded at invoice level but 0
under incorrect per-line rounding. Equal prices across distinct plans
avoid the same-plan-switch restriction.

## T5: opening-day replacement, old-cycle sealing and replay

See [complete golden B0 records](fixtures/t5-opening-replay.json). With
Basic 1001 and Plus 2002, start an untrialed Basic cycle on day 0 and
immediately switch to Plus. The day-30 close produces one Plus line
[0,30), amount 2002, then renewal opens [30,60) in Plus. A fresh switch
to Basic **after** the day-30 advance changes only the new cycle. Its
day-60 invoice contains one Basic line [30,60) and amount 1001. The
first invoice remains Plus and no zero-length line appears. At day 60,
exact replay of the day-30 advance returns its identical historical
receipt (new step); fresh advance to 30 is time_regression. A subsequent
read confirms day-60 cycle state and exactly two invoices. Fresh equal-day
advance to 60 emits no event. This is a fixed golden, not a reference oracle.

## T6: selection near a future price/version

Use B3. Plus p1=2002 effective day 0 and Plus p2=2401 effective day 40.
Also include plan Future f1=3000 effective day 43. At day 36, a trial
start on Future fails plan_not_yet_available, while a nonexistent name
fails unknown_plan. Start trial s on Plus day 36. Jump to day 44: s
converted at day 41, selected p2, and opened [41,71) at 2401 even
though p1 was effective on the trial signup day. A fresh start on
Future on day 44 succeeds, but replay of the early failed key is
still plan_not_yet_available. With no switch for s, day 71 seals
I(s,41) with p2, amount 2401.

Additional B3 check: make p3 effective at day 42 (after the same day-41
boundary but before jump target 44). The invoice retains p2, not p3.
For an already active subscription, an interior switch to known
Future before day 43 fails plan_not_yet_available without consuming a
switch slot; same effective-day-or-later fresh request can succeed.

## T7: service end and collection at the horizon

- B2 or B3: day 9,970 nontrial or day 9,965 with trial are both valid
  starts leading to [9,970,10,000). Start a day later with a fresh ID
  and available plan: horizon_exceeded. Jump to 10,000; exactly one
  invoice issued, then service_ended(reason horizon), with
  service_end_day_exclusive = 10,000 and final included service day
  9,999. No invoice for the trial. A later command on day 10,000 may
  still attempt collection; success pays, failure exhausts because
  due + 1 exceeds the horizon. Split those terminal outcomes into
  independent fresh traces. With pending cancellation at this boundary,
  service_ended(reason cancelled) follows the invoice, not horizon.
- Separate B2 Retry3 run: start untrialed at 9,969. The day-9,999
  close ends service (a renewal would exceed the horizon); failure #1
  that day schedules due = 10,000 exactly. Advance to 10,000 then
  failure #2 exhausts (candidate due 10,002), after two records.
- B0–B3 cancelled trial z at exclusive day 5 (T4) has final included
  service day 4; ended snapshot emits explicit null cycle/trial
  fields, false cancel_pending, cancelled end reason. Ended
  cancellation cannot be cleared by a fresh subsequent reactivate.

## T8: idempotency independent of implicit current day and client

B0 Basic active [0,30). At day 20 client c's switch to Plus with key k
fails invalid_change_day. Advance to 30; client c's identical op+
payload and key k still returns the cached failure. Client d using
key k independently succeeds and changes the new cycle to Plus.
Client c using key k for a different op returns key_conflict even
if the different op would otherwise be rejected; the original failure
remains cached. A second fresh switch to basic on that day fails
already_switched_today. A replay of d's accepted switch during
a later cycle returns its day-30 snapshot, without consuming that
later cycle's switch slot. A fresh permitted switch is still accepted.

## Golden record status and interpretation

T0–T8 outlines plus exact T5 records are public calibration designs.
There is no implementation, oracle output or scored case. T2 step 7
is an advance command followed by a separate attempt command, each with
its own step label/write key. T3's configured key `close` is assigned to
its own day-35 advance in its independent run. Use the normative
[schema](schema.md) to expand outline rows into full records; never
infer omitted example fields or turn prose rows into implicit multi-ops.
