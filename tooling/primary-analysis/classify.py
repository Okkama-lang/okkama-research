#!/usr/bin/env python3
"""Classify manually adjudicated, synthetic H2/H3 calibration observations."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys


class InputError(ValueError):
    """The observation record fails the calibration schema."""


ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
COMPILE = {"accepted", "semantic_rejection", "configured_lint_denial", "setup_failure"}
RUN = {"correct", "incorrect", "dynamic_reject_correct"}
NECESSITY = {"required", "unresolved", "not_required", "alternate_no_edit"}


def exact(obj, expected, label):
    if type(obj) is not dict or set(obj) != set(expected):
        raise InputError(f"{label} must have exactly {', '.join(expected)}")


def value(obj, key, choices, label):
    actual = obj[key]
    if actual is not None and (type(actual) is not str or actual not in choices):
        raise InputError(f"{label}.{key} has an unsupported value")
    return actual


def flag(obj, key, label):
    actual = obj[key]
    if actual is not None and type(actual) is not bool:
        raise InputError(f"{label}.{key} must be true, false or null")
    return actual


def count(obj, key, label):
    actual = obj[key]
    if actual is not None and (type(actual) is not int or actual < 0):
        raise InputError(f"{label}.{key} must be a nonnegative integer or null")
    return actual


def h2_arm(arm, label):
    exact(arm, ("control_passed", "compile", "targeted_reason", "warning", "runtime"), label)
    control = flag(arm, "control_passed", label)
    compile_result = value(arm, "compile", COMPILE, label)
    targeted = flag(arm, "targeted_reason", label)
    flag(arm, "warning", label)
    runtime = value(arm, "runtime", RUN, label)
    if compile_result != "accepted" and runtime is not None:
        raise InputError(f"{label}: only a compiled program can have a runtime observation")
    if compile_result != "semantic_rejection" and targeted is not None:
        raise InputError(f"{label}: only a semantic rejection gets a mechanism judgment")
    if control is not True:
        return "invalid_control"
    if compile_result == "semantic_rejection":
        if targeted is True:
            return "targeted_static"
        return "wrong_mechanism" if targeted is False else "missing_mechanism_judgment"
    if compile_result == "configured_lint_denial":
        return "configured_lint_denial"
    if compile_result in ("setup_failure", None):
        return "setup_failure" if compile_result else "missing_compile"
    return runtime if runtime is not None else "missing_runtime"


def h2_pair(case):
    s = h2_arm(case["S"], f"{case['id']}.S")
    a = h2_arm(case["A"], f"{case['id']}.A")
    outcomes = {"targeted_static", *RUN}
    if s not in outcomes or a not in outcomes:
        outcome = "invalid"
    elif (s, a) == ("targeted_static", "incorrect"):
        outcome = "successor_only_prevention"
    elif (s, a) == ("targeted_static", "dynamic_reject_correct"):
        outcome = "successor_earlier_detection_only"
    elif (s, a) == ("incorrect", "targeted_static"):
        outcome = "ordinary_only_prevention"
    elif (s, a) == ("dynamic_reject_correct", "targeted_static"):
        outcome = "ordinary_earlier_detection_only"
    elif (s, a) == ("incorrect", "incorrect"):
        outcome = "shared_counterexample"
    elif s == a:
        outcome = "targeted_static_parity" if s == "targeted_static" else "behavior_parity"
    elif s == "targeted_static" or a == "targeted_static":
        # The other program was correct. No prevented defect was observed.
        outcome = "one_static_other_correct"
    elif s == "incorrect" or a == "incorrect":
        outcome = "behavior_difference_with_error"
    else:
        outcome = "different_valid_outcomes"
    return outcome, {"S": s, "A": a}


def h3_arm(arm, label):
    exact(
        arm,
        (
            "refactor_completed", "frozen_clients_build", "frozen_old_oracle_passed",
            "frozen_observation_api_unchanged",
            "remediated_clients_build", "remediated_old_oracle_passed",
            "alternate_frozen_clients_build", "alternate_old_oracle_passed",
            "remediation_client_edits", "remediation_api_edits",
            "composition_edits", "necessity",
        ),
        label,
    )
    complete = flag(arm, "refactor_completed", label)
    frozen_build = flag(arm, "frozen_clients_build", label)
    frozen_oracle = flag(arm, "frozen_old_oracle_passed", label)
    frozen_contract = flag(arm, "frozen_observation_api_unchanged", label)
    remed_build = flag(arm, "remediated_clients_build", label)
    remed_oracle = flag(arm, "remediated_old_oracle_passed", label)
    alternate_build = flag(arm, "alternate_frozen_clients_build", label)
    alternate_oracle = flag(arm, "alternate_old_oracle_passed", label)
    client = count(arm, "remediation_client_edits", label)
    api = count(arm, "remediation_api_edits", label)
    count(arm, "composition_edits", label)
    needed = value(arm, "necessity", NECESSITY, label)
    for build, oracle in (
        (frozen_build, frozen_oracle), (remed_build, remed_oracle),
        (alternate_build, alternate_oracle),
    ):
        if oracle is True and build is not True:
            raise InputError(f"{label}: a successful oracle requires its successful build")
    if needed == "not_required" and any(n not in (0, None) for n in (client, api)):
        raise InputError(f"{label}: no-edit review contradicts positive required edits")

    if complete is not True:
        return "incomplete_refactor"
    if (
        frozen_build is True and frozen_oracle is True and frozen_contract is True
        and (client, api) == (0, 0)
    ):
        return "compatible"
    if frozen_contract is None or (
        None in (frozen_build, frozen_oracle)
        and not (frozen_build is False and frozen_oracle is None)
    ):
        return "missing_frozen_observation"
    if needed == "alternate_no_edit":
        # The manual judgment identifies the alternative as legal and complete
        # without contract edits. Its build and oracle are recorded separately.
        # The failed first attempt stays in the unchanged input record.
        if alternate_build is True and alternate_oracle is True:
            return "compatible_via_reviewed_alternative"
        return "unverified_alternative"
    if (
        needed == "required"
        and remed_build is True
        and remed_oracle is True
        and client is not None
        and api is not None
        and client + api > 0
    ):
        return "verified_required_edits"
    return "unresolved_remediation"


def h3_pair(case):
    cap = h3_arm(case["cap"], f"{case['id']}.cap")
    projection = h3_arm(case["projection"], f"{case['id']}.projection")
    compatible = {"compatible", "compatible_via_reviewed_alternative"}
    resolved = compatible | {"verified_required_edits"}
    if cap not in resolved or projection not in resolved:
        outcome = "unresolved"
    elif cap in compatible and projection in compatible:
        outcome = (
            "compatibility_parity"
            if cap == projection == "compatible"
            else "no_advantage_after_reviewed_alternative"
        )
    elif cap == projection == "verified_required_edits":
        outcome = "both_require_edits"
    elif cap in compatible:
        outcome = "cap_compatibility_advantage"
    else:
        outcome = "projection_compatibility_advantage"
    return outcome, {"cap": cap, "projection": projection}


def records(cases, names, classify, track, unresolved):
    if type(cases) is not list:
        raise InputError(f"{track} must be an array")
    result = []
    seen = set()
    for case in cases:
        exact(case, ("id", *names), f"{track} case")
        key = case["id"]
        if type(key) is not str or not ID.fullmatch(key) or key in seen:
            raise InputError(f"{track} case IDs must be valid and unique")
        seen.add(key)
        outcome, arms = classify(case)
        result.append({"id": key, "category": outcome, "arm_findings": arms, "record": case})
    totals = Counter(row["category"] for row in result)
    pending = totals.get(unresolved, 0)
    return {
        "planned": len(cases),
        "eligible": len(cases) - pending,
        "unmeasured": pending,
        "counts": dict(sorted(totals.items())),
        "cases": result,
    }


def classify(document):
    exact(document, ("version", "scope", "h2", "h3"), "document")
    if type(document["version"]) is not int or document["version"] != 1:
        raise InputError("version must be integer 1")
    if document["scope"] != "synthetic_calibration":
        raise InputError("only synthetic_calibration records are accepted")
    return {
        "version": 1,
        "scope": "synthetic_calibration",
        "h2": records(document["h2"], ("S", "A"), h2_pair, "h2", "invalid"),
        "h3": records(document["h3"], ("cap", "projection"), h3_pair, "h3", "unresolved"),
    }


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError("JSON object has a duplicate key")
        result[key] = value
    return result


def no_constants(_value):
    raise InputError("only standard JSON values are accepted")


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("observations", type=Path)
    args = cli.parse_args(argv)
    try:
        with args.observations.open(encoding="utf-8") as source:
            data = json.load(source, object_pairs_hook=unique, parse_constant=no_constants)
        report = classify(data)
    except InputError as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError):
        print("FAIL: observations must be readable UTF-8 JSON", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
