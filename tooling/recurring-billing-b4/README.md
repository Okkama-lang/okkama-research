# B3 → B4 public exploratory source recount

From a checkout containing both stage directories and the G01 scanner:

```sh
python3 -B tooling/recurring-billing-b4/token_recount.py . . . | cmp tooling/recurring-billing-b4/token-results.json -
```

The arguments are the repository-shaped B3, B4 and scanner trees, in that
order. Run against source at research commit `794b4f2` and reconcile the
result's per-file SHA-256 with the pinned record. The JSON includes the
scanner SHA-256 as well. Python 3 and Git checkout are sufficient.

Counts are for the first-party application source in the named paired
files, with comments and whitespace excluded and strings/punctuation
retained. The G01 scanner is a limited lexer, not the language compiler.
The script asserts exact equality of token streams (including positions by
line) after prefixing three spaces to every nonblank line of each actual
source file. This tests one spacing perturbation; it is not a claim that
all formatting rewrites preserve syntax, and the transformed sources were
not compiled. Change counts use Python difflib SequenceMatcher, with
autojunk disabled and exact kind/spelling equality, and are not necessarily
minimal edits. A replacement contributes separate additions and removals.

Java's pre-Wire region includes imports, language scaffolding and protocol
types; its tail includes Wire and remaining program code. Okkama's ledger
and domain also contain scaffolding and are not a pure business-rule
subtotal. This is a transparent structure-oriented source count, not a
cognitive-load score, proof of language superiority, or benchmark.
