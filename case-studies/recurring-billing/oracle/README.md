# Independent synthetic recurring-billing reference

Stdlib Python 3.8+; offline deterministic CLI, all four revisions. Only the
reviewed domain contract and canonical schema were used. This implementation
and its independently authored checks were not fitted to walkthroughs,
expected fixtures, or a candidate. It is not a real payment system.

Run: `./oracle.py config.json < commands.jsonl`. A malformed input exits 2
with a stderr diagnostic and no stdout. The diagnostic is not protocol.
Run checks: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v`.

Implementation choices:
- A finite JSONL trace is fully validated before any engine operation. Blank
  records, BOM, duplicate keys, decimals/exponents and non-JSON tokens fail.
  A final record without a newline is accepted. JSON's integer -0 is equivalent
  to 0; the schema requires integer syntax but does not forbid that spelling.
- Value snapshots are detached for every response and retry receipt. Internal
  invoice data is mutable by convention only for collection state and history.
- Simulated time advancement repeatedly selects the least due (day, ID).
  This is deliberately a transparent reference, not a performance candidate.
- `after_failure(ordinal, actual_day)` returns None or a proposed integer day.
  This injection is for tests of the retry boundary, not a public command.
  Invalid or nonfuture proposals are recorded as exhausted. The CLI selects
  only the bundled policies. No policy behavior is invoked at b0/b1 through CLI.
- The draft mentions marking unknown operations in earlier versions as
  inapplicable; all named operations in schema v1 are available in b0–b3,
  so this adds no separate output tag. An unknown operation is malformed.
- A start on a day where its plan is not yet available produces the named
  business error before the horizon check. An opening-day same-plan switch
  fails without consuming the slot; any subsequent fresh switch following
  an accepted switch that day first fails the consumed-slot check.

Limitations: No cross-language or independent-golden equivalence established
by the author. Deliberately buffers finite input and is not suitable for
performance conclusions or for deployment.

## Independent golden verification

A separate integrator ran the oracle unchanged against the independently
authored T5 fixture: 12/12 typed receipts matched, including ordered event
arrays and cached replay. This checks B0 example T5, not full coverage of
all four revisions or equivalence with a competing implementation. The
ten unit tests authored without the golden are separate from that golden.

From this directory:

```sh
python3 check_golden.py ../fixtures/t5-opening-replay.json
```
