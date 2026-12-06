"""Classify the R calibration cases without rewriting any compiler logs."""
import csv
from pathlib import Path

root = Path(__file__).resolve().parent / "artifacts"
expected = {
    "h2_01_control": "current captured events=2",
    "h2_01_history": "current captured events=2\naudit authorized events=1",
    "h2_02_bare": "current authorized events=1",
    "h2_02_control": "current captured events=2",
    "h2_02_unrelated": "current captured events=2",
    "h2_03_control": "audit captured events=2\ncurrent captured events=2",
    "h2_03_discharge": "audit captured events=2\ncurrent authorized events=1",
    "h2_03_explicit_ignore": "current authorized events=1",
    "h2_04_captured": "rejected invalid_state\ncurrent captured events=2",
    "h2_04_control": "current captured events=2",
    "h2_05_control": "current captured events=2\naudit authorized events=1",
    "h2_05_exceeds": "rejected exceeds_remaining\ncurrent authorized events=1",
    "h2_06_control": "current captured events=2\naudit authorized events=1\naudit captured events=2",
    "h2_06_stale": "current authorized events=1\naudit authorized events=1\naudit captured events=2",
}
with (root / "results.tsv").open() as stream:
    results = list(csv.DictReader(stream, delimiter="\t"))
wanted = {(policy, case) for policy in ("default", "deny") for case in expected}
if len(results) != len(wanted) or {(r["policy"], r["case"]) for r in results} != wanted:
    raise SystemExit("missing, duplicated, or unexpected result row")
for row in results:
    policy, case = row["policy"], row["case"]
    stem = f"{policy}-{case}"
    diag = (root / f"{stem}.compile.stderr").read_text()
    if case == "h2_02_bare":
        level = "warning" if policy == "default" else "error"
        assert f"{level}: unused `Result` that must be used" in diag, row
        assert "current.borrow().capture(100);" in diag, row
        if policy == "deny":
            assert "requested on the command line with `-D unused-must-use`" in diag, row
            assert (row["compile"], row["run"]) == ("1", "NA"), row
            continue
        assert "on by default" in diag, row
    else:
        assert not diag, (row, diag)
    assert (row["compile"], row["run"]) == ("0", "0"), row
    assert (root / f"{stem}.run.stdout").read_text() == expected[case] + "\n", row
    assert not (root / f"{stem}.run.stderr").read_text(), row
print("PASS: 28 compile configurations; 27 exact runtime traces; one targeted lint denial")
