# Oracle calibration fixtures
These hand-derived examples are calibration/self-controls, not untouched scored samples and not experimental results. Each line pairs an input with its exact expected output. Feed only the in objects to the adapter in sequence. The baseline G01 starts from empty state and is identical in Delta 2.

Response schema has an exclusive result, error, summary, timeline or summaries discriminator. Successful commands include payment, with amount only when money moves. Errors contain only step and error. Replay keeps the original domain response with the new step. Envelope rejection never enters replay storage. Capture remaining = authorized - captured; refund remaining = captured - refunded. Posting the last refundable unit yields refunded; subsequent fresh refund is invalid_state before amount or policy validation. The Delta 3 limit is per refund, not cumulative.

Treat JSON field order/whitespace as immaterial, but reject duplicate fields, invalid types (including booleans or decimal tokens where integer tokens are required), and unknown fields. Pair responses in sequence by step. Timelines promise (at, ASCII-key) order, not command chronology; never sort timeline or response stream in the comparator. Summaries may be reordered, but duplicate or missing IDs and different values must fail. Keep raw streams. A policy-call spy is an internal test double and not part of the wire format.

Self-controls: reverse s16 summaries (pass); duplicate or remove a member/change totals (fail); swap s11 or s14 events or append a duplicate/rejected movement (fail); swap response rows without changing step IDs (fail); change s09 to invalid_amount or s10 to invalid_state (fail); reorder JSON properties (pass); introduce a duplicate raw JSON field (fail).

Delta 1 follow-on: authorize 100, capture 40, observe partially_captured and totals (100,40,0); capture 60, observe captured and (100,100,0). Baseline rejects each capture with partial_not_supported and stays authorized. Declare the changed responses explicitly in the stage manifest.

Delta 3 follow-on: authorize/capture 100, attempt refund 101 (exceeds_remaining; no policy call), try 31 twice (policy_denied; policy called once), try 30 twice (applied once; policy called once), observe partially_refunded and totals (100,100,30) and one refund event. Default AllowEligible allows 31 and 30 once each, total 61. Prepare individual fixtures for decline, empty/unknown reads, full refund followed by a fresh refund, and signed bounds.

No candidate executable or comparator has been run with this fixture yet. The acceptance gate is an independent state oracle, comparator self-tests, and clean execution against pinned candidate toolchains.
