# Runtime and memory track · methodology audit

**Draft for review.** Starting point for [#1371](https://github.com/Okkama-lang/okkama/issues/1371)
and [#1388](https://github.com/Okkama-lang/okkama/issues/1388). No timings or
rankings were produced. This track asks whether equivalent work and guarantees
carry measurable execution or memory costs; it does not score language design,
replace semantic experiments, or set a release gate.

## What we can reuse

- The [public calibration](https://github.com/Okkama-lang/okkama-research/tree/06b8b34a7d510675f64c4c9eac856d78af0ad66d/case-studies/payment/fixtures/)
  is a contract seed: G01 tests a serial, in-memory ledger; G02 adds partial
  capture/refund and retry behavior; G03 tests both refund policies. They are
  **correctness controls**, not performance-sized data, and not held-out
  evidence. The comparators already separate expected behavior from the adapter,
  preserve timeline order and compare unordered snapshots by typed membership.
- Pinned Okkama ecosystem: [micro suite protocol v2](https://github.com/Okkama-lang/okkama/blob/ff74aa0aaf2ef922e3928179ca26634ef4c72faf/bench/micro/README.md)
  has independent checksums, warmup control, batched gross monotonic time,
  immutable raw records and explicit invalid/inconclusive states. Reuse those
  ideas. Its reported ns/iteration is a composite and cannot identify one
  operation, dispatch, or allocation. Do not copy its noise threshold as a
  confidence interval. [Ownership gate](https://github.com/Okkama-lang/okkama/blob/ff74aa0aaf2ef922e3928179ca26634ef4c72faf/bench/ownership/README.md)
  is a local matched-control precedent, not a result transferable to this study.
- Use the official v0.7.4 Linux x86-64 Okkama+Sparrow artifact at
  `ff74aa0aaf2ef922e3928179ca26634ef4c72faf`. Freeze package hash, exact build
  inputs and matching stdlib. Use the same verified SPB with
  `SPARROW_CORE_INTERPRET=0` (JIT) and `=1` (interpreter) as two separate
  cells. Check `okkama --version`, `sparrow --version`, binary and SPB digests,
  and `sparrow check`; clear mode-confounding debug, GC stress and verification
  flags on all primary runs. Keep a separate diagnostic cohort and record its
  instrumentation, not a forced GC or tracing flag in one language's real run.
  No claim about a JVM backend for Okkama v0.7.4.

## Two equivalent-work workloads

**W1 · asynchronous-free transaction and statement batch.** A seeded generator
creates many independent synthetic accounts and a manifest of admitted
operations. Start with G01 semantics common to all five implementations.
Use fresh authorization and capture, deliberate decline and rejected
transition/amount, exact success/error retries and key conflicts, then both
point snapshots and ordered timeline/statement export. The scalable trace has
interleaved account IDs so data structure size/replays vary; preload or create
the same initial snapshot in all arms. Primary W1 measures UTF-8/JSONL decode,
ledger apply, and encode to the same buffered sink. Retain a separate
predecoded domain-only cohort only after it has a common adapter with equivalent
preconstruction and output semantics. As soon as all five arms support G02/G03,
add an explicitly separate revision with partial operations and a fixed
policy; do not pad G01 with synthetic busy loops or compare G02 implementations
with G01 implementations.

**W2 · loopback HTTP JSON apply-and-observe.** A common instrumented client
sends bounded POST command batches and reads real receipt and statement bodies
from equivalent servers. Match HTTP/1.1 TCP keepalive, request and response
structure, limits, timeout/error semantics, complete response reads, payload
sizes and request batches. Reuse W1's domain and seed. Partition IDs by client
lane; at most one outstanding mutation chain per lane; use equal scheduling and
ordered reads, with no global cross-lane snapshot until all writers finish.
This allows bounded concurrency without conflating legal arrival-order
differences with correctness. Test 1 and 8 lanes, both semantics-equivalent;
set separate fixed offered-load cells and cap pending requests. Report scheduled
send time, actual send time, completion, queued time, timeout and dropped
requests. Do not silently substitute a closed-loop result for an open-loop
latency claim. Matched split client/server CPU affinity; loopback, not WAN/TLS.
No database or durable acknowledgment is included. Only add a separate DB
cohort if every arm has the same server build, preload/snapshot procedure,
transactions, SQL/schema, isolation, connection pool and durable commit
contract; log query/transaction counts. Do not shorten a request or report
empty GET, discarded bodies, no-op service, or mock sleeps as equivalent work.

**Evidence of equal work.** For each arm, compare actual typed receipt stream
against the independent oracle outside the measured interval (capture sinks
remain configured equally). Assert exact per-lane sequences, expected errors,
replayed effects but no duplicate commits, final per-account summary and
timeline, actual counts for accepted/replayed/rejected operations and writes,
bytes sent and full response bytes read, bounded pending count, and end-of-run
state/export digest. Include sentinel IDs probed by the common client after
request drain and before shutdown wherever applicable (fresh process per
measured fork). Store canonical bytes and digest separately from raw byte
counts; whitespace or key order can differ but transport must not skip output.
Record any logging condition as a separate matched cell with the same sink,
structured fields, level and flush rule, or disable it across every arm; no
substitution of stdout, file or discarded log for another. Use test-only
counters for observer integrity, not force artificial allocation in primary
timings. Errors, incomplete output and timeouts invalidate correctness;
no extrapolation from a matching checksum alone.

## Acquisition and analysis

1. **Build, startup, warm, and tail are separate.** Build once from a clean
   checkout per prescribed build replicate, fixed profiles and dependency
   caches; report clean build and cached build separately. Do not time package
   download, compiler daemon startup, or JSON trace generation as execution.
   Launch compiled native/bytecode/class artifacts directly, never `go run`,
   `cargo run`, `scala run` or source runner in runtime timings. Pin Java and
   Scala to the same exact OpenJDK version/vendor, explicit heap/GC/flags,
   dependency/compiler artifacts and classpath, with same class loading and
   startup regime documented. Cold means fresh process with declared OS
   cache state (no claim of a cold filesystem without observing it): from
   parent monotonic spawn to first *verified complete* response; separately
   record ready, last response and normal drain/shutdown. W1 batch interval
   begins after a common ready barrier in warmed forks; include the decode,
   domain work, encode and sink backpressure intentionally, never startup.
2. **Warmup.** In calibration sweep multiple W, 2W, 4W input sequence sizes or
   prelude lengths with fixed distribution. Choose and preregister a single
   sufficient comparable work prefix per workload before primary measurement.
   Use actual same-process warmups with disposable/disjoint account state and
   identical reset policy; warmup itself must pass. Report remaining JIT/GC
   activity separately via logs, and call it a warmed phase unless stationarity
   is supported. Preserve cold data for all arms; Java/Scala are not penalized
   by comparing warmed native with fresh JVM, or mixed JVM flags. Follow the
   fork and warmup separation illustrated by [OpenJDK JMH samples](https://github.com/openjdk/jmh/tree/master/jmh-samples),
   but use one process-level harness for the polyglot workloads.
3. **Variance pilot and blocking.** On a dedicated quiet host, start with
   8 balanced blocks across at least two sessions per size (initially 1k,
   10k, 50k account groups, actual command counts logged). Every block runs one
   fresh process per arm with identical input, equilibrated starting state and
   pinning, in a recorded balanced randomized rotation; paired Okkama-only
   rechecks may use balanced ABBA/BAAB. Keep build replicate, session,
   phase/window and host separate; compare same-host same-day paired data.
   Calibrate sample count/size without consulting direction of effects, based
   on variance between blocks, JIT sensitivity, host cap and tail event counts.
   Start primary design at a declared fixed number of blocks (e.g. minimum 12,
   or larger if pilot-based interval width requires it within budget); lock
   sizes/warmup/order/budget/meaningful effect band first. No additional runs
   chosen because direction disappointed. Report nominally insufficient
   precision as inconclusive. Use per-fork distributions and paired
   bootstrap over independent balanced blocks (stratify by session/binaries if
   prespecified; do not bootstrap individual requests as independent forks).
   Report p50/p95/p99 per fork and state sample sizes (preregister minimum for
   usable tail and choose full runs, not selective windows). Keep timeout/drop
   rate with latency; do not convert only-success timings into a service win.
   Gross metrics, no universal baseline subtraction. Follow
   [Kalibera & Jones, ISMM 2013](https://kar.kent.ac.uk/33611/) regarding
   hierarchical variation/repetition; release noise heuristics are not statistics.
4. **Metrics and comparability.** Primary: verified commands/s (W1), server
   request end-to-end p50 and p99 at declared offered load (W2), time to first
   verified response (cold). Secondary: elapsed, user/system CPU and CPU per
   command, successful/total/load counters, bytes, peak RSS (Linux
   [getrusage](https://man7.org/linux/man-pages/man2/getrusage.2.html) per
   child, ru_maxrss in KiB), steady RSS snapshots at fixed phase barriers.
   MaxRSS is a historical high-water mark, not live heap; for multiprocess
   server, record PID scopes and, separately, cgroup memory peak or
   simultaneous sampling if available; do not sum unsynchronized peaks.
   Client CPU/RSS stays separate. Record classloading, GC time/count,
   runtime managed heap and allocator traffic in separate diagnostic reruns.
   These are not interchangeable: Go
   [runtime/metrics](https://pkg.go.dev/runtime/metrics) heap allocation and
   goal counters, Java/Scala
   [ThreadMXBean](https://docs.oracle.com/en/java/javase/21/docs/api/jdk.management/com/sun/management/ThreadMXBean.html)
   approximate allocated bytes over participating JVM threads or JFR profiles,
   Okkama engine internal counters (need precise source audit for names/scope),
   Rust instrumented
   [GlobalAlloc](https://doc.rust-lang.org/std/alloc/trait.GlobalAlloc.html)
   requested alloc/realloc bytes with probe scope/allocator recorded. Note
   whether native buffers, JIT memory, sharing/fragmentation, dead
   allocations or runtime threads can escape each measure. Disclose unavailable
   counters; compare gross RSS across identical platforms, allocations only
   within verified equivalent instrumentation scopes. Never derive one from
   the other or claim an allocation counter establishes the cause of an
   end-to-end timing difference.

## Build first, then run

- Implement and review a seeded public trace generator with expected manifest,
  neutral oracle verification and adversarial *ordinary correctness* mutations
  (skip write, lose replay, wrong snapshot, unordered receipt). Build the
  same driver and adapter contract for cold, warm and HTTP. Freeze timing
  boundaries, workload reset, language toolchains, dependency/stdlib/artifact
  hashes, commands, common timeout and sink. Semantics checks must precede
  comparisons. W2 needs equivalent HTTP entrypoints and a paced open-loop
  client; the public payment repo currently has JSONL calibration only.
- Create a harness that records an immutable per-fork run manifest and
  disposition; parent monotonic timer, exact child exit/signal, separate
  stderr/raw stdout/event stream, CPU/RSS using audited Linux counters,
  payload volumes, environmental telemetry and explicit random seed/order.
  Start on a Linux x86-64 dedicated host, not a busy shared CI executor.
  Freeze CPU model, topology/affinity, frequencies/power/thermal conditions,
  kernel, container image and quotas, RAM, JVM/Rust/Go flags/threads and
  background load. Capture deviations and reset policies; all unexplained
  invalid/inconclusive rows remain in the record. No release tasks or Mac build
  queue touched.
- Create an analysis script that reconstructs per-fork results from raw
  records, verifies hashes/version/phase, marks invalid/incompatible without
  ranking, and outputs within-language cost/benefit pairs where a real
  matched ablation exists. Java, Scala, Rust, Go and two Sparrow modes are
  descriptive engineering context, not causal estimates of a language
  feature. Multiplicity and environment scope go in the report. Phase 2
  billing becomes an additional workload only after neutral conformance.
- **Not ready to time:** public calibrated G01 CLI builds do not yet imply
  equivalent scale-separated warmed service drivers, matching G02/G03 scope,
  six identical HTTP cells, a dedicated host or pinned primary block design.
  This document is a blueprint only; code and verified infrastructure remain
  separate deliverables and no score will be produced until those gates pass.
