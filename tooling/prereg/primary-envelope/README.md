# Proposed experiment-release envelope: dummy-only prototype

**The production release path is intentionally absent. Do not pass real
holdouts, real nonces, or real judgment records to this tool.** This is a
local consistency prototype for how an experiment-release gate might bind
F0, two evaluator commitments, F1 patches, reviewer metadata and evidence.
It neither opens an experiment for scoring nor scores, compiles or executes
one. The separate synthetic-calibration classifier is not a scored input.

## Test

Uses the public strict F0 verifier as a local module; no third-party
dependencies or network needed. From the repository root:

```sh
PYTHONPATH="$PWD/tooling/prereg" \
  python3 -m unittest discover -s tooling/prereg/primary-envelope -v
```

All nine case IDs, files, observations and 32-byte nonces in these tests
are dummy fixtures generated under temporary directories. The fixed dummy
nonces are **not** a model for generating real salts; a real custodian would
use two independently generated 32-byte random values. To use the prototype
outside the tests, place the public F0 verifier directory on `PYTHONPATH`:

```sh
python3 validate_prototype.py dummy-envelope.json --root dummy-repo \
  --pin-f0 TRUSTED_F0_FILE_SHA256 \
  --pin-f1 TRUSTED_F1_FILE_SHA256 \
  --pin-envelope TRUSTED_ENVELOPE_FILE_SHA256 \
  --tasks dummy-tasks.json --task-nonce dummy-tasks.nonce \
  --oracle dummy-oracle.json --oracle-nonce dummy-oracle.nonce
```

Supply pins from a separately trusted source, not a document's claims about
its own hash. Pins refer to exact raw file bytes, not Git blob IDs or
pretty-printed JSON. Exit 0 means only that the supplied dummy files met
the proposed checks; status 1 reports a failure. The CLI never prints
either packet, its filename or its nonce.

## Proposed local schema (not adopted)

All objects use strict UTF-8 JSON with duplicate and unknown keys rejected.
A **pin** is `{"path": "relative/repository/file", "sha256": "<lowercase sha256>"}`.
Files must resolve inside the supplied root. A review declaration is
`{role: "reviewer", id, status: "signed_off", receipt: pin}`, with the exact
reviewer identifier already declared at F0. These are checkable declarations,
not digital signatures or a proof of who signed.

| Record | Exact fields and binding |
| --- | --- |
| F0 | Existing v1 `phase: "frozen"` schema, independently pinned by the caller and verified at its file revision. The two public holdout digests and case counts come from it. |
| F1 | `version: 1`, `phase: "dummy_adaptation_locked"`, `f0_sha256`, `artifacts` (nonempty pins), `checks`, `review`, `cases`. Checks `baseline_binding`, `patch_complete`, `scope_review` must each be `passed`. F1 review receipt and patch refs must be present in F1's independently pinned artifact inventory. |
| F1 case | `{id, track, patches}`. Patch keys are S/A (H2) or cap/projection (H3). Each value is the exact patch file pin. A shared file may have one F1 artifact entry referenced from multiple arms. The digest identifies bytes, not that the patch is legal, applied, or a particular Git commit. |
| Local envelope | `version: 1`, `scope: "dummy_production_prototype"`, `status: "dummy_reveal_authorized"`, `f0` and `f1` (pins), `checks`, `review`, `cases`. Checks `reveal_authorized`, `custody_reviewed`, `first_outcomes_retained` must each be `passed`. This schema cannot accept `synthetic_calibration` or a real `primary` scope. |
| Envelope case | `{id, track, arms}` with the same arm keys as F1. Each arm has `{classification, reviewer_id, evidence}`, using a track-specific manual classification from the prototype vocabulary and a nonempty array of file pins. Related reviews and classifications do not leave this local run. |
| Each revealed packet | A dummy `{version: 1, scope: "dummy_production_prototype", packet: "tasks" or "oracle", cases: [{id, track}, ...]}`. The prototype accepts only opaque ID inventories, not domain cases, expected answers or reason rubrics. |

The envelope, F0 and F1 pins and declared pass/sign-off metadata are checked
before reading either dummy reveal. To model the commitment convention each
packet uses exact UTF-8 JSON bytes with sorted keys, compact separators,
non-ASCII characters encoded as UTF-8 rather than escaped, no BOM, no nonfinite
values and one final LF. It checks each independently as
`SHA-256(raw 32-byte nonce || exact canonical packet bytes)`, requires distinct
nonces, then verifies complete matching case IDs and track labels across
task, oracle, F1 and judgment inventories. Duplicate IDs fail; the inventory
must have six H2 and three H3 cases. Manual labels must identify the frozen
reviewer and link to present evidence with a matching file hash.

## Production prerequisites not implemented here

- Confirm the actual F1 and release schemas, trust anchors from a published
  revision, reserve-case policy and clock/order records; the dummy packet
  inventory deliberately omits task bodies, rubric, reserve mechanics, and
  the meaning and correctness of a manual classification.
- Establish genuinely independent custody, access control, and authentic
  reviewer approvals. A string field cannot attest identity, chronology,
  authorized reveal or non-exposure. Verify which review/receipt authority is
  appropriate before implementation, rather than relabeling these dummy fields.
- Verify artifact applicability to exact F0 source trees, reproducible
  execution and first-attempt logs, complete expected-versus-observed evidence
  and a separately approved scoring entrypoint. A content digest never proves
  that an artifact was run or that a scope check was actually performed.

The checker assumes an immutable local fixture repository during each call.
For production, also define immutable handoff or snapshot semantics that
avoid races between checking inputs and using them. There is deliberately no
flag or command that turns this prototype into an operational scoring gate.
