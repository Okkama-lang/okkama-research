# Go recurring-billing reference, B4 exploratory adaptation

The unchanged [Go B0–B3 baseline](../go-b3/) was independently pinned
at research commit `592be40` before adapting it. This folder adds the
[scheduled switch requirement](../../b4-scheduled-switch.md). It uses Go's
standard library only and includes the prior Go retry spy and golden runner.

The deferred plan is private to the account and is not represented on the
public subscription snapshot. The shared receipt layer handles original
request keys. Renewal first seals the prior cycle, then either consumes the
scheduled plan and looks up its price on the boundary, or discards it when
service ends. Quote selection changes only the new cycle. No invoice code,
collections, public response fields, retry, or proration logic changes.

From this folder with Go 1.22+ and Python 3:

```sh
go test ./...
go vet ./...
out=$(mktemp -d)
go build -o "$out/b4" .
(cd ../go-b3 && go build -o "$out/b3" .)
python3 check.py "$out/b4"
python3 check_b4.py "$out/b4" "$out/b3"
```

Verified on Go 1.26.1 (darwin/arm64). The adapted binary passes the
13 previous public fixtures (143 receipts) and four whole-trace invalid
inputs. It matches all 65 typed receipts across six B4 configuration runs,
including eight from a no-schedule trace under B3 configuration. The pinned
B3 binary separately matches that same eight-receipt control. Both reject a
trace containing a schedule under B3 before writing any result.

A temporary business-rule variant that selected price on the jump target
instead of the renewal boundary failed the boundary-replay fixture at the
renewal receipt. It is not part of this candidate. These public controls
check behavior; no performance, human comprehension, or comparative
maintainability conclusions follow from them.
