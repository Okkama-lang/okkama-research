# Recurring billing · Scala 3 reference baseline

One executable implements the existing B0–B3 public controls; the pinned
configuration selects semantics without changing the adapter. No subsequent
requirements or held-out inputs were used. The reference uses immutable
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
```

`build` checks SHA-256 hashes for Scala 3.3.7 and dependencies and invokes
the Scala compiler directly. It compiles into ignored `.build/`. The run
entry point takes a configuration file and reads JSON Lines on stdin. The
check compares typed results against the independent Python oracle and the
existing public Java B3 runner's captures, covering previous revisions as
well. It also verifies malformed inputs are rejected without partial output.
