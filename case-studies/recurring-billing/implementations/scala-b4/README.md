# Recurring billing · Scala 3 B4 candidate

This exploratory candidate starts from the independently built
[Scala B3 reference](https://github.com/Okkama-lang/okkama-research/commit/99da9aaca3169b42d8d8f49f7f190e8ff9304301)
and adds [scheduled renewal changes](../../b4-scheduled-switch.md). It retains
B0–B3 behavior and does not expose the new operation before B4. The reference uses immutable
case classes/enums for service states, commands, events, accrual and
snapshots; the serialized single-process runner owns the current maps.
`Domain.scala` describes domain values, `Billing.scala` owns behavior,
and `Main.scala` is transport and validation only. Retry behavior can be
injected as an ordinary pure Scala function without changing the interpreter
or wire protocol. No timing or human-ergonomics conclusions are supported.

Prerequisites: JDK 21, curl, Python 3. From this directory:

```sh
./build
python3 check_public.py ../.. -- ./run
python3 check_b4.py ../../fixtures/b4
```

`build` checks SHA-256 hashes for Scala 3.3.7 and dependencies and invokes
the Scala compiler directly. It compiles into ignored `.build/`. The run
entry point takes a configuration file and reads JSON Lines on stdin. The
check compares typed results against the independent Python oracle and the
existing public Java B3 runner's captures, covering previous revisions as
well. It also verifies malformed inputs are rejected without partial output.

The pending plan is part of active internal state, not a change to the
subscription wire schema. Closing and invoicing happen before choosing the
next plan; opening resolves its version at the actual renewal boundary.
