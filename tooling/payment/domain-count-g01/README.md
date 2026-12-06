# Public G01 calibration: source size

## Formatting correction: Okkama vs Java

The physical-line table below is a source inventory, not a cross-language verbosity result. The same domain regions contain **1,325 Okkama and 1,284 Java lexical tokens** (+3.2%) when comments and whitespace are ignored. Excluding structural separators `{}[](),;.` yields **793 and 705** (+12.5%). If all mixed regions are instead included in domain, the counts are **1,483 and 1,284** (+15.5%), or **888 and 705** (+26.0%) without separators. The alternatives expose the classification sensitivity; they do not measure readability, cognitive effort, maintenance cost or all languages.

Reproduce with `python3 token_count.py /path/to/upstream | cmp token-counts.json -`. The limited lexer validates coverage against the pinned line map; it is not a general parser. A test verifies that wrapping a compact Java guard without changing its tokens leaves the count unchanged.

## Physical source inventory

| Implementation | Application source | Domain regions | Boundary/glue | Mixed | Other |
|---|---:|---:|---:|---:|---:|
| Okkama | 393 | 237 | 143 | 13 | 0 |
| Go | 180 | 104 | 47 | 28 | 1 |
| Scala | 125 | 84 | 41 | 0 | 0 |
| Java | 153 | 106 | 47 | 0 | 0 |
| Rust | 305 | 159 | 107 | 38 | 1 |

**Result:** this particular Okkama implementation has more application lines and more domain-region lines than the other four. Assigning every mixed line to domain would not change that result (Okkama 250; Go 132; Scala 84; Java 106; Rust 197). It is **not** a count of individual business rules, a cognitive-load metric, proof of language safety, or a language ranking. Implementation choices and formatting are uncontrolled. The count used shipped formatting, not a minified or normalized rewrite.

## Identical scope and provenance

- Source archive: [Okkama Research at 474d2a58](https://github.com/Okkama-lang/okkama-research/tree/474d2a58cd348802c68ea9aae6c585bd83d43aed). Counted only the five first-party application implementations under `implementations/`. Script reads blobs directly from the pinned commit, verifies exact source and fixture bytes against the [calibration checkpoint commit 55813e7](https://github.com/Okkama-lang/okkama-research/blob/55813e737e992e68163090d704435d005e76c789/tooling/payment/calibration-checkpoint.md), and checks the published fixture digest. That checkpoint reports 16/16 matched public G01 responses per implementation, including both Okkama modes. This source-count pass did not re-execute the ledgers.
- Shared behavior: in-memory serial ledger; authorize/decline, full capture, expiry, failed-write precedence and non-mutation, request replay and conflict by payment and key, summaries and timeline ordered by timestamp then ASCII key. Summary-list ordering is not contractual. The public fixture hits authorization, capture, expiry, replays of successful and failed writes, changed timestamp, validation precedence, ordered timeline and projections; it does not exercise every branch (e.g. declined or partial capture) or prove equivalence across all inputs.
- Only prevalidated, shared G01 inputs: no JSON envelope rejection comparisons, no refund or later delta, no concurrent/durable behavior, no unrestricted integer-precision claim. Scala's adapter converts through ujson Double; G01's integers are exactly representable. Neither adapter correctness outside this scope nor independent equivalence for all valid G01 inputs was tested here.
- Separate excluded buckets: no test source or generated output tracked in the measured application paths; shared test runner, comparator/oracle, generated/archived receipts and installed dependencies are not charged to any candidate. The single public fixture has 16 data rows, counted separately, not application code. Java build/run shell scripts, Scala CLI directive comments, Rust package manifest/lock/toolchain metadata and language README files are not included. No hidden or later evaluation cases used.

## Reproduce

Clone the public research repository next to this file (directory `upstream`), or pass its clone path to the counter:
```sh
git clone https://github.com/Okkama-lang/okkama-research.git upstream
./count.py upstream > counts.check.json
cmp counts.json counts.check.json
python3 -m unittest -v
```

Only Git and Python 3 are needed; works without fetching additional data once both Git commits are present. `manifest.json` declares inclusive 1-based path/ranges; `counts.json` provides per-file digest, counts and every counted line by category to support independent reclassification. Each code line must be accounted for once; overlapping ranges, absent code classifications and out-of-range endpoints fail.

## Counting rules and interpretation

- **Physical code** means nonblank source line with a non-comment token. Braces, declarations, imports, attributes, and tooling syntax on ordinary code lines count; a line with both a comment and code counts once. No logical statement count: for instance Java commonly writes guard + return on one line, where Okkama expands both into multiple lines. Scala indentation removes closing-brace lines. A raw string's blank interior line is excluded. The small shared lexer handles the constructs observed here (line and non-nested block comments, escaped quoted strings, Go backticks, Rust lifetimes); not a language parser and not suitable as-is for arbitrary nested block comments, raw Rust strings, Scala triple-quoted strings/interpolation, or Okkama fenced literals. All comment delimiters in the pinned files were inspected; none appears in strings.
- **Domain** means first-party modeling or execution of the shared domain, including typed commands/results, state and journal structures, replay keys, observable summary and timeline projection, and domain-side collection plumbing. It does not mean every line in these regions is itself an independent decision. **Boundary** includes input reading/decoding, wire validation assumptions, command construction from wire values, response serialization, process I/O, and package/module boilerplate. **Mixed** is counted once in application total and kept out of the strict domain subtotal where the same physical line integrates a domain outcome/projection with protocol tags, envelope dispatch/assembly, or a boundary-dependent encoding of a domain identity. Whole mixed data declarations include their structural lines; an import or structural line follows the containing classification except imports used solely for app/module setup. **Other** is nonblank code outside any contractual requirement (the incidental Go sort of summary membership, Rust debug-only invariant assertion).
- Notable manual decisions: Go event, summary and outcome struct regions share domain data with explicit JSON tags; Rust mixes typed commands and deserialization, and has some combined derive attributes and read-result assembly lines. Java passes independent transport-free records to Jackson; generated serialization and synthesized record equality are outside handwritten-line totals. Scala passes transport-free ADTs and typed projections to ujson glue. For Okkama, caps' domain observation contracts are in the domain region, the layout/mapping to JSON is boundary, and lines such as selecting unknown-payment while directly assembling JSON remain mixed. Okkama's concatenated receipt key is mixed because it relies on a validated alphabet, whereas tuple/key-record identity is domain data.
- Approximate source map for audit, ranges inclusive (not an alternate count):

| Requirement | Okkama | Go | Scala | Java | Rust |
|---|---|---|---|---|---|
| Authorize, decline, capture and expiry | ledger.ok:61–78,102–131,214–245 | main.go:74–118 | Ledger.scala:44–71 | PaymentLedger.java:91–125 | main.rs:122–191 |
| Replay, conflicts, failed writes | ledger.ok:157–212 | main.go:120–131 | Ledger.scala:73–90 | PaymentLedger.java:71–89 | main.rs:193–204 |
| Read projections/order | ledger.ok:36–52,80–100,133–149,247–258; main.ok:17–50 | main.go:47–49,137–160 | Ledger.scala:38–42,92–99 | PaymentLedger.java:41–43,52–69 | main.rs:94–104,208–224 |

One concrete difference worth investigating: Okkama materializes the timestamp/key sort with two stable passes and rematerialization, while Scala can express the same ordering with one tuple-key `sortBy`; Go writes the comparator directly, Rust compares tuples, and Java composes comparator methods. Okkama also makes immutable updates and cap observations explicit; Scala also stores immutable case classes/maps, while the other carriers can mutate their in-memory store. These explanations are candidate-specific; no isolated intervention, reading-effort measurement, semantic statement inventory, or optimization experiment was performed.
