# Serial room reservations: open cross-language replication

One room has integer booking slots from 0 through 23, on one hypothetical day.
Nothing represents a server, clock, user, queue, or concurrent writer. Each
command is applied to the preceding resulting state, starting with no bookings.

## Contract

Input is a caller-validated UTF-8 line protocol. Commands are exactly
`book ID START END`, `move ID START END`, `cancel ID`, or `get ID`.
IDs are one to twelve lowercase ASCII letters; days and time zones do not
enter this model. START and END are signed decimal integers in [-99, 99].
Malformed transport is out of scope; the runner's fixture is valid transport.
Each line receives exactly one JSON object with string `op`, `id`, and
`status`. An accepted book/move/read additionally returns integer `start`
and `end`. Cancellation and errors have no additional fields.

All intervals are half open; valid iff `0 <= start < end <= 24`. Adjacent
reservations do not conflict. Precedence for competing errors:
* Book: existing ID (`duplicate`), invalid interval (`invalid_interval`),
  overlap (`overlap`); otherwise `booked`.
* Move: unknown ID (`unknown`), invalid interval, overlap with any *other*
  ID; otherwise `moved`. Moving to the same interval succeeds.
* Cancel: unknown ID, otherwise `cancelled`. A cancelled ID can be reused.
* Get: unknown ID, otherwise `found`.

Rejections leave the entire previous state intact. In particular, an overlap
must not erase the previous booking or free its slots. Commands with invalid
intervals are *well-formed transport* and produce domain errors, not crashes.

## Evidence

The handwritten fixture specifies every expected typed response. The neutral
oracle models occupancy as 24 discrete slots by booking ID. Java and Okkama
instead compare intervals, so the oracle does not reuse their overlap
predicate. Only documented behavior on these finite cases is measured.
This open AI-assisted comparison cannot establish human comprehensibility,
relative effort, performance, concurrent correctness, or a language advantage.

## Reproduction

Run `python3 -B check.py /path/to/okkama-0.7.4-linux-x86_64` with Java 21
on PATH. The script verifies the official compiler and Sparrow binary hashes,
checks the Okkama source and bytecode, runs the neutral oracle, a Java 21 source
program, then Sparrow in JIT and interpreter mode. It compares all typed JSON
objects and fails on extra keys, receipts, output, or any stderr. JDK 21 itself
is not byte-pinned; the script records its version with the results.
