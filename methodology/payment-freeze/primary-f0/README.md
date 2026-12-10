# Primary payment pilot: F0 binding candidate

This directory holds the public inputs for the fixed nine-slot H2/H3
experiment. The first, already-public Okkama implementation and its fixtures
were not rewritten. Use the existing [manual protocol](../operating-protocol.draft.md)
with its exact bytes pinned in the manifest. No execution time or human data.
The public controls do not become scored observations.

The permitted comparisons and source scopes are summarized in
[public-controls/review-scope.md](public-controls/review-scope.md).
[Reproduction commands](public-controls/public-replay.md) check the Linux
x86_64 v0.7.4 public controls. Git blob sizes, modes and SHA-256, binary and
stdlib file digests, and the observed toolchain/environment are pinned.
The per-run receipt index files record digests of archived outputs; they do
not assert a reviewer or a program can reconstruct outputs from digests alone.

The [role and packet-review record](roles-and-packet-review.md) binds
internal AI responsibilities. Task and evaluator packets are separated. A
valid manifest read is a byte check; it does not authorize publication,
release of task instructions, release of oracle, or scoring. Those events
need their own ordered review and custody records. Frozen baseline before
task-only release; scoped adaptation F1 plus review before oracle access.
No replacement slots and no pooling engines. The proposed dummy-only
primary-envelope verifier is not used on real packets.
