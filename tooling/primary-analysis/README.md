# Synthetic calibration classifier

This standard-library Python tool is a dry run of the public
[payment pilot decision rules](https://github.com/Okkama-lang/okkama-research/blob/a275383e/methodology/payment-pilot-preregistration.md).
It does **not** read compiler logs, assign reasons automatically, run any
candidate, or accept held-out or primary data. Human or AI reviewer judgments
must be explicitly recorded as observations; passing the schema proves
neither valid judgment nor experimental independence.

```sh
python3 -m unittest -v test_classify
python3 classify.py observations.json
```

Input is UTF-8 JSON with exactly `version: 1`,
`scope: "synthetic_calibration"`, `h2: []`, and `h3: []`. Case IDs are
unique within each track and use ASCII letters, digits, dot, underscore or
hyphen, starting with a letter or digit. Only the fields listed below are
accepted. Use `null` for unmeasured values, not `false` or zero. Empty arrays
are allowed for synthetic tests. Undefined or contradictory input structure
fails rather than silently dropping a record.

## H2 input and decision

Each case is `{"id": "test-id", "S": {...}, "A": {...}}`. The matched arms
are successor and guarded ordinary immutable action. Both include:

| Field | Observation |
| --- | --- |
| `control_passed` | Boolean or null; the positive control compiled and produced its required observation |
| `compile` | `accepted`, `semantic_rejection`, `configured_lint_denial`, `setup_failure`, or null |
| `targeted_reason` | Boolean or null; only for semantic rejection, whether reviewer confirmed locked family/location |
| `warning` | Boolean or null; retained separately and never used as semantic rejection |
| `runtime` | `correct`, `incorrect`, `dynamic_reject_correct`, or null; only for accepted source |

For example, the synthetic row below exercises true prevention under the
decision rule, not evidence about a compiler:

```json
{
  "id": "synthetic-loss",
  "S": {"control_passed": true, "compile": "semantic_rejection", "targeted_reason": true, "warning": false, "runtime": null},
  "A": {"control_passed": true, "compile": "accepted", "targeted_reason": null, "warning": false, "runtime": "incorrect"}
}
```

Semantic rejection vs accepted/incorrect is directional prevention;
semantic rejection vs correct dynamic rejection is earlier detection only.
Both directions are preserved. Both accepting incorrect behavior is a shared
counterexample, never parity. A wrong or unadjudicated rejection reason,
failed control, setup failure, lint denial or missing runtime observation
makes the primary pair ineligible. Contextual Rust lint modes are outside
the S/A input; a denial is never scored as a language semantic exclusion.

## H3 input and decision

Each case is `{"id": "test-id", "cap": {...}, "projection": {...}}`.
Both arms include:

| Field | Observation |
| --- | --- |
| `refactor_completed` | Boolean or null; the variant meets the prescribed private refactor |
| `frozen_clients_build`, `frozen_old_oracle_passed` | Separate Boolean or null observations of the original refactor |
| `frozen_observation_api_unchanged` | Boolean or null; manual exact contract check, including access and scope |
| `remediated_clients_build`, `remediated_old_oracle_passed` | Boolean or null; observations after client/API remediation |
| `alternate_frozen_clients_build`, `alternate_old_oracle_passed` | Boolean or null; unchanged-client test for a separately reviewed legal alternate without contract edits |
| `remediation_client_edits`, `remediation_api_edits`, `composition_edits` | Nonnegative counts or null; count semantic edits, not lines; composition tracked separately |
| `necessity` | `required`, `unresolved`, `not_required`, `alternate_no_edit`, or null |

The original variant is compatible only when it completes the refactor,
preserves the locked observation API, builds with the frozen typed clients,
passes the old oracle, and needs zero client/API edits. An alternate observed
to pass is evidence **against** needing remediation only if independently
judged legal and complete without contract edits (`alternate_no_edit`).
It never overwrites the first attempt. Directional credit requires a
compatible arm and a comparator whose positive remediation edit count was
reviewed as necessary, with both a successful remediated build and matching
old oracle. A build or oracle failure without accepted remediation is
unresolved, not zero edits. Zero/zero compatibility is parity.

## Output and use boundary

The JSON report keeps every original record, its category and effective
per-arm findings. Each track separately reports `planned` (number of rows
provided), `eligible`, `unmeasured`, and category counts including unresolved
rows. This does not infer a planned denominator from hidden packet sizes;
if a planned case was not observed, include it as a record with null
observations. Case counts do not estimate population rates. There is no
weighted or cross-language winner score.

F0 would need the production analysis entrypoint and validation, intentionally
absent here. Before any primary run, pin that separate code and rubric, and
independently verify held-out eligibility and actual review evidence. There is
no switch that promotes these records to primary evidence; do not relabel or
backfill synthetic or public calibration records. Nothing here includes actual
manual mechanism judgments or private evaluator artifacts.
