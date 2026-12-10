# Project role and packet-review record

Public baseline source: f5eeb506e7f8575cef9da70fc0e6d17c45798653.
Owner authorized proceeding with the primary study. Repository publication
and any reveal remain separate events; the timestamp of this file is not a
release receipt.

Project-local role identifiers identify distinct AI sessions for this run:

| Identifier | Role | Access before first reveal |
| --- | --- | --- |
| payment-pilot/candidate-01 | Candidate adaptation | Public baseline and protocol only |
| payment-pilot/evaluator-01 | Evaluation packet author and storage custodian | Private task and oracle packets |
| payment-pilot/rubric-reviewer-01 | Separate evaluator-side packet/rubric reviewer | Private task and oracle packets, no candidate edits |
| payment-pilot/public-reviewer-01 | Separate public provenance reviewer | Public sources and controls only |
| payment-pilot/coordinator-01 | Release coordinator acting for project owner | Public binders, hashes and approval receipts only |

Project AI sessions run under common infrastructure. This is procedural
separation and internal review, not an external review, independent human
replication, or a guarantee of hardware-enforced isolation. No participant
data are collected. Candidate handoff uses the authorized task-only channel,
not access to the evaluator workspace. The custodian must log recipient,
content class, commitment and time; the oracle may be released to the
evaluator only after reviewed F1 is published and verified.

Evaluator-side review, 2026-12-10T17:15:43Z: packet design approvable.
The reviewer independently recomputed both commitments over exact canonical
raw UTF-8 JSON with distinct 32-byte nonces, checked six H2 and three H3
opaque slots, checked both archived and current digests and salt separation,
and checked paired H2 source anchors, permitted phases and H3 typed producer
scope against the pinned public sources. V1 was blocked during peer review
and is not eligible. No candidate build, primary run, independent execution
of the reference, or reveal supported this static review.

- Task-only commitment: 293d5cd9f8cd955dacd2ec52212506cfc91d38a9dc79c36bc39937b108f36be5
- Evaluator-only commitment: 32d1317f354f145c5d4764020825a98c42d4b69e01ed8f274a84ae2828df5b6c

The public reviewer independently verified the exact 195-file Git inventory
and the 511 release bin/lib file digests against the official archive, all 16
full-only arm/engine control receipts, and the four H3 baseline results.
The same reviewer checked the committed Delta 1 raw hashes; the coordinator
separately reran all 16 public Delta 1 typed controls. The public control
review was not the evaluator-side review or approval of any primary outcome.
