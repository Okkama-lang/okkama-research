# Payment pilot: draft public candidate inventory

This inventory is not a freeze, an evaluator packet, a sealing utility, a
scoring run, or a whole-study F0 manifest. It selects only committed public
sources at `Okkama-lang/okkama-research@34ec59372bd73ca0efed04d3fbe66b640bf0d3c4`.
It neither consumes nor records private task/oracle bundles, nonces, or
adjudication. Nothing was published by the recipe.

## What is locked for this rerun

`paths.txt` is the candidate input allowlist. `candidate-inventory.json` is a
deterministically sorted byte inventory (Git modes, blob IDs, lengths,
SHA-256s). At runtime it is regenerated from exact Git blobs and verified
against the extracted tree and shipped inventory. Local worktree edits or
untracked files cannot enter the run. Paths identify:

- **Original G01 implementation**: `implementations/okkama/{main,ledger,wire}.ok`.
- **H2 candidates**: `case-studies/payment/scaffold-delta1/{arms/A.ok,arms/S.ok,scaffold.ok}`.
  Includes the matched baseline/Δ1 JSONL gateway and both public typed controls.
  `exact-observer.ok` is the shared complete typed observer for separate
  history/current/outcome reads. Legacy `consumer.ok` is only a smoke
  observer. The exact observer's attempted-action diagnostic stream is
  independent of the visible dispatch markers; stderr is not a journal event.
  Rejection before dispatch and persistence are not measured by this recorder.
- **H3 candidates**: `case-studies/payment/h3-baseline/arms/{cap,projection}`,
  both stored totals before any private representation change. The per-arm
  `CONSUMERS.sha256` explicitly includes summary/timeline/membership
  consumers and supporting main/wire bytes. The cap timeline return type
  `@Movement` is itself locked, not assumed abstract by the cap. The
  separate H3 copy of the input fixture/comparator is checked for exact equality
  to the canonical public control. No refactor patches are selected.
- **Public oracle interface/checks**: `tooling/payment/payment_oracle.py` and
  `payment_compare.py`. The latter validates public fixture commands and
  compares outputs/exit code, not necessarily raw output order for the sole
  unordered `summaries` set. The oracle receives input JSONL only.
  Original G01 and four H3 cells additionally require byte-identical public
  stdout. The independent Python oracle can use different valid summary-set
  ordering. G03 fixtures are selected only because upstream oracle/comparator
  unit tests need them; no G03 candidate run or receipt is claimed here.

## Reproduce

Obtain the official Linux x86_64 v0.7.4 archive and a public repository
checkout containing the pinned commit. `pins.json` pins the archive, both
binary digests, tool release, tool source commit, locale, timezone and engine
switches. The runner extracts exact release bytes into a temporary directory
instead of using an installed compiler. Linux x86_64, Bash, GNU coreutils,
Git and Python 3 are required. No network is used after providing the inputs.

```bash
./run.sh /path/to/okkama-research /path/to/okkama-0.7.4-linux-x86_64.tar.gz /path/to/new-output
(cd /path/to/new-output && sha256sum -c RECEIPTS.sha256)
```

Recipe structure: `run.sh` checks platform, revision and toolchain then
launches `run-controls.sh` under a sanitized environment. Unit test log,
public oracle inputs/streams/verdicts, original G01 build and raw results,
H3 raw results, and upstream matched H2 control verdict logs are retained.
The upstream H2 runners compare temporary raw stdout/stderr internally and
discard those temporary files. `receipts/environment.txt` is the observed
host/software receipt, not a hermetic host-image pin; SPB content, timing
and host metadata are not claimed bit-reproducible across environments.
`receipts/RECEIPTS.sha256` attests file contents of this execution, not
judgments about unseen cases. No timing is part of this recipe.

## Remaining F0 decisions, public side

1. **Identity and scope:** adopt exact release/revision and source/licensing
   metadata, select a reproducible evaluator environment (or document
   allowed variation), explicitly select contextual arms and dependencies,
   and identify authorship, affiliations, AI involvement and independent
   reviewer. This draft records observations, does not certify reviewers or
   evaluator independence. No repository-level license is assumed.
2. **Allowable edits:** approve exact H2 caller ranges and invariant arms,
   guards, observer and controls. Pin the diagnostic reason/category/location
   mapping, not compiler prose. For H3 approve per-arm producer-only scope
   for the initial compatibility attempt and the exact frozen clients and
   signatures; commit an equal fix/remediation opportunity and report
   semantic client, public API and composition edits separately. Private
   storage changes are eligible, new requirements/partial operations/policy
   substitution are not H3 observations.
3. **Comparisons and exclusions:** adopt the final immutable protocol,
   public oracle interface and scored analysis revision/commands; separate
   compile exclusion from warning, wrong-reason/setup failure, dynamic
   rejection, accepted-correct and accepted-incorrect. Retain the first
   outcomes; exclude public controls and trivial restatements from primary
   evidence; a failed H2 positive control is unmeasured, not prevention.
   H3 unchanged-build and exact semantics are both required; zero/zero is
   parity and unresolved failure is not zero edits. Predeclare handling of
   invalid/pathological runs, reserves, reruns, reviewer dissent and remaining
   uncertainty before exposure. Public G01/G02/observer passes establish
   neither scored compatibility nor equal eligibility for unseen variants.
4. **Gate:** assemble the full-study manifest and the separately reviewed
   packet commitments via their authorized workflow, and publish F0 before
   opening the task packet. This draft can supply public candidate byte and
   tool receipts only; it is not evidence that the gate is open.

Publication subset: retained text receipts and normalized local path prefixes
in the aggregate log; excluded generated SPB files, which the recipe rebuilds.
The published receipt checksum list was recomputed over exactly this subset.
