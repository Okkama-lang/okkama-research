#!/usr/bin/env python3
"""Finite effect-aware successor model; not a model of the entire compiler."""
from dataclasses import dataclass
from itertools import product


@dataclass(frozen=True)
class Observation:
    original: int
    result: tuple[str, int | None]
    effects: tuple[str, ...]


def step(units: int, delta: int, rejects: bool, logs: bool, prior: tuple[str, ...]):
    staged = units + delta
    # Staging writes a local replacement, while emitting an effect changes
    # the external trace immediately and is not part of that local map.
    effects = prior + (("attempt",) if logs else ())
    return Observation(units, ("refused", None) if rejects else ("ok", staged), effects)


def main():
    scenarios = 0
    for units, delta, rejects, prior in product(
        (0, 7, 9), (-1, 0, 2), (False, True), ((), ("earlier",))
    ):
        quiet, loud = (step(units, delta, rejects, log, prior) for log in (False, True))
        assert quiet.original == loud.original == units
        assert quiet.result == loud.result
        if rejects:
            assert loud.result == ("refused", None)
        else:
            assert loud.result == ("ok", units + delta)
        assert quiet.effects == prior and loud.effects == prior + ("attempt",)
        assert quiet != loud
        scenarios += 1
    print(f"PASS: {scenarios} scenario pairs; equivalent results/old state, different traces")


if __name__ == "__main__":
    main()
