# Recurring billing · canonical observable schema v1

Normative alongside the [domain contract](README.md). Types below are
implementable without choosing language or runtime. No candidate/harness code
or held-out fixture is defined here.

## Transport and configuration

A run receives one config object and a sequence of command objects. Start
empty with day 0. For a CLI adapter the config is an explicit JSON file
argument and stdin/stdout are UTF-8 JSON Lines (one record per line). A fixture
can store `config` plus ordered `{in,out}` pairs; the harness supplies **only**
config and input commands to the adapter. Every key listed below is required;
no unknown keys, duplicate object keys or coercions are allowed. JSON `null`
below denotes explicit absence, not omitted field. Property order and
whitespace are not compared, arrays are ordered. Integers have plain JSON
integer syntax (no decimal/exponent); accept bounds before constructing
candidate inputs. IDs, including step, key, revision, client, plan and
subscription IDs, match `[a-z0-9_-]+`, length 1–64 ASCII bytes. Step is unique
within input trace. A harness must reject malformed config or any malformed
command before invoking an adapter for that trace; no golden response or
partial-execution semantics for malformed inputs.

Config object:

| Field | Type |
| --- | --- |
| `revision` | `b0`, `b1`, `b2`, or `b3` |
| `retry_policy` | `single` at b0/b1; explicit `retry3` (reference arm) or `retry2` (comparison arm) at b2/b3; required, no omitted default |
| `catalog` | Nonempty array of `{plan, versions}`; strictly sorted by ASCII plan ID |
| Each version | `{version, effective_day, unit_price}`; each version array nonempty, ordered by unique increasing effective day, with distinct version IDs within that plan |

All days are integers 0–10,000 unless an internal proposed boundary is checked
before formation. `unit_price` is 1–1,000,000,000. Catalog constraints in
the domain contract depend on revision.

## Commands and envelopes

Every command has `step` (ID) and `op` (one tag below). Writes additionally
have `client_id` and `key`. No implicit defaults or optional args.

| `op` | Additional operation fields (those beyond envelope) | Successful `result` |
| --- | --- | --- |
| `advance` | `day` (Day) | `{day}` (requested/reached day) |
| `start` | `subscription_id`, `plan`, `trial` (Boolean) | Subscription snapshot after operation |
| `cancel` or `reactivate` | `subscription_id` | Subscription snapshot after operation |
| `switch` | `subscription_id`, `plan` | Subscription snapshot after operation |
| `attempt` | `invoice_id` (InvoiceId), `decision` (`success` or `failure`) | Invoice snapshot after operation |
| `read_subscription` | `subscription_id` | Subscription snapshot at read |
| `read_invoice` | `invoice_id` | Invoice snapshot at read |
| `list_invoices` | `subscription_id` | Array of Invoice snapshots, ascending cycle start; [] for existing subscription without invoices |

All three reads above have only `step`, `op`, and indicated operation fields;
unknown ID returns `not_found`. `InvoiceId = {subscription_id, cycle_start_day}`.
Structured equality applies; the invoice ID belongs to an actual full
cycle only once that cycle is closed.

Response is **exactly one** of
`{step, op, result, events}` or `{step, op, error, events}`.
`error` is the domain code string in the contract's precedence table or
`key_conflict`. Business errors and reads always have `events: []`. A write's
idempotency comparison uses every typed operation-specific field and tag
under its `(client_id, key)`; exclude only `step`. Exact replay returns
cached `op`, original result or error, and original event array **by value**,
with current step. Replay does not reflect newer invoice/subscription state.
A conflicting payload returns its current `op` and `step`, no events, and
does not replace the first receipt. Ignoring key order is not allowing array
reordering or semantically different types.

## Read and receipt value records

### Subscription

Always `{subscription_id,state,plan,cancel_pending,trial_end_day,cycle,service_end_day_exclusive,end_reason}`.
`state` is `trial`, `active`, or `ended`; `plan` is current/last chosen
plan ID. `cycle = {start_day,end_day}`. The following table specifies exact
unused values; `cancel_pending` is Boolean in all cases.

| State | `trial_end_day` | `cycle` | `service_end_day_exclusive` | `end_reason` |
| --- | --- | --- | --- | --- |
| trial | exclusive Day | null | null | null |
| active | null | billable interval | null | null |
| ended | null | null | exclusive Day | `cancelled` or `horizon` |

`cancel_pending` is false at creation and in ended snapshots. Next boundary
can be read from trial end or active cycle end; no separate value can disagree.

### Invoice

Always `{invoice_id,issued_day,cycle,pricing_policy,lines,amount,state,next_due_day,attempts}`.
`issued_day = cycle.end_day`, `invoice_id.cycle_start_day = cycle.start_day`.
`pricing_policy = "invoice_half_up_30_v1"` in all revisions. `lines` is the
nonempty contiguous segment array in order; each line is
`{start_day,end_day,plan,version,unit_price,numerator}`, where numerator
is `unit_price * (end_day - start_day)`. `amount` is the single rounded
invoice total, not a second representation of line amounts.
`state` is `collectible`, `paid`, or `exhausted`; `next_due_day` is a Day
only in collectible, otherwise null. `attempts` is ordered from ordinal 1;
a record is `{ordinal,day,decision,next_due_day}`, where the last field is
the due day produced by **that** attempt or null on terminal outcome and
does not change with later attempts. Paid implies exactly one successful
attempt, which is last. Exhausted implies last attempt failed. Positive
amount invoices are collectible at issue, `next_due_day = issued_day` and
the attempts array is empty. No face-value adjustment on payment/retry.

## Events

There is no public append-only journal query in this case. Events in receipts
are deterministic facts observed in the response stream; golden checks also
read invoice/attempt counts and current state. Events always carry the
`kind` tag and actual `day`; fields below are **in addition** to those two.
They never carry request keys, stable UUIDs, host timestamps, or a
candidate-specific sequence number.

| `kind` | Remaining fields | Emitted when |
| --- | --- | --- |
| `trial_started` | `subscription_id, plan, trial_end_day` | A trial starts |
| `cycle_opened` | `subscription_id, plan, version, unit_price, cycle` | Nontrial start, trial conversion, or renewal |
| `cancellation_scheduled` | `subscription_id, effective_day` | Accepted cancel; `effective_day` is its next boundary |
| `cancellation_cleared` | `subscription_id` | Accepted reactivate |
| `plan_switched` | `subscription_id, prior_plan, plan, version, unit_price` | Accepted switch, after selecting effective version |
| `invoice_issued` | `invoice_id, amount` | Closing a paid-service (billable) cycle, before any renewal or service end |
| `service_ended` | `subscription_id, reason` | At exclusive service end, reason `cancelled` or `horizon` |
| `collection_attempted` | `invoice_id, attempt, state` | Accepted attempt; `attempt` equals the new history record, `state` equals invoice state after attempt |

Write acceptance gives exactly that op's event, except `advance` emits zero
or more boundaries. Trial conversion emits only `cycle_opened`, not both an
activation and an open. Cancelled trial emits only `service_ended` (no
invoice). Active close emits `invoice_issued` then `cycle_opened` or
`service_ended`; neither precedes issue. Advance uses actual boundary day in
all fields and follows ordered (day, ASCII subscription ID) boundary order,
then within-boundary event order. Clock-only advance emits []. A new
non-advance command uses current logical day, and processed receipts are
ordered by input order. For comparing split vs jumping advancement, flatten
**first-application** event arrays (not replay copies) and compare read-back
snapshots; individual `advance` results differ as expected.
