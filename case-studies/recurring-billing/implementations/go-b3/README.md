# Go recurring-billing reference, B0–B3 public calibration

This standard-library-only Go adapter covers the normative recurring-billing
contract in [the case study](../../README.md) and [schema](../../schema.md).
It is a new comparator, not a B4 implementation or a study of Go developer effort.
The baseline is intentionally pinned before any B4 code. The author used the
public specification and could see the public oracle; case-level equality here
is calibration, not independent or blind evidence.

The engine uses typed commands, plans, subscriptions, accrual lines, invoice IDs
and attempts; the in-memory store is private to the engine. A narrow retry
function is the B2/B3 policy boundary. The JSONL executable validates the entire
trace before dispatch. Receipts snapshot result values before later operations
can alter them. The existing Python oracle runs only in the comparison script,
never in execution of the Go adapter.

Reproduce from this folder with Go 1.22+ and Python 3. The initial verification
used Go 1.26.1 (darwin/arm64); no dependencies are downloaded.

```sh
go test ./...
go vet ./...
out=$(mktemp -d)
go build -o "$out/billing" .
python3 check.py "$out/billing"
```

The check compares all 13 existing public B0–B3 traces: 143 typed receipts match
the committed goldens in both the Go adapter and Python oracle. It also rejects
four malformed whole traces before any response, including duplicate object
fields, a non-integer number, wrong types, and a repeated step label. The Go test
checks that retry policy is not called for successful, early, terminal, or replayed
attempts. No timing or cognitive-load conclusions follow from these checks.
