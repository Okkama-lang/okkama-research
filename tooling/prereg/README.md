# Verify a payment-pilot freeze

Python standard library only. From the directory containing the verifier:

```sh
python3 verify_freeze.py path/to/freeze.json --root path/to/repository
python3 verify_freeze.py path/to/freeze.json --root path/to/repository \
  --packet tasks --bundle path/to/tasks.json --nonce path/to/task-nonce.bin
python3 verify_freeze.py path/to/freeze.json --root path/to/repository \
  --packet oracle --bundle path/to/oracle.json --nonce path/to/oracle-nonce.bin
python3 -m unittest -v test_verify_freeze
```

The first command validates manifest v1 metadata and exact file bytes before
any reveal. The other commands additionally check the selected commitment
against the exact revealed bundle bytes, without reserializing JSON. Each
nonce file contains exactly 32 **raw bytes**, not hex or base64. Use separately
generated nonces for tasks and oracle. Neither reveal input's contents
are printed. Exit status 0 means the requested checks passed, 1 means a
check failed, and 2 means invalid command syntax.

The only accepted top-level fields are:

| Field | Required value |
| --- | --- |
| `version` | integer `1` |
| `phase` | string `frozen` |
| `protocol` | one object with `path` and `sha256` |
| `artifacts` | nonempty array of objects with `path` and `sha256` |
| `holdout` | object with `algorithm` = `sha256(nonce\|\|bundle)`, distinct `task_digest` and `oracle_digest` commitments, integer `count_h2` = 6 and integer `count_h3` = 3 |
| `roles` | separate resolved public strings for `candidate_author`, `evaluation_author`, and `reviewer` |

Paths are normalized repository-relative POSIX filenames. Symlinks may not
escape the supplied root or alias another pinned file. All hashes use lower-case
hexadecimal SHA-256, with the all-zero placeholder disallowed. Hash protocol and
artifact **file bytes**, not a Git blob ID or reformatted copy. Unknown fields,
duplicate keys and unresolved/draft values are rejected.

This is a byte-level guard, not a verification of the full study design.
The process and pinned artifacts distinguish the F0 protocol/baseline freeze
from the F1 adaptation-patch lock. A checksum does not prove custody or
prevent early access to the oracle. A reviewer still needs to confirm that the pins cover all required inputs,
that the public role labels accurately describe people or AI workers, and that
the cases, counts and independent custody are real. Passing without a reveal
does not authenticate the bundle; passing with a reveal does not verify its
scientific contents or authorize a scored run. Keep the bundle and nonce private
until the protocol permits reveal; never include them in the frozen repository.

[freeze.template.json](freeze.template.json) is deliberately incomplete and rejected by the verifier.
