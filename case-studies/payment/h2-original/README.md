# Matched original G01 candidates: full capture only

**Public calibration, not F0, not a held-out experiment.** Unlike an otherwise
passing Δ1 executable, this candidate implements the original **full-only**
contract. Its module only models authorized, declined, captured and expired
states. Refund is not a transition or command in this stage; the wire summary
still reports the original refunded total of zero.

## Matched treatment

S stages a successor result; A constructs the corresponding fresh immutable
value with the same guards. The domain guard sequence is identical: state
eligibility, positive amount, no over-capture, then exact-full requirement.
A valid fresh amount strictly below the authorization must return
`partial_not_supported`, leave the authorized snapshot unchanged, and append
no movement. Full capture is allowed once. Expiry rules and replay precedence
are inherited from the public phase. A fresh refusal is cached without
posting; an exact replay returns its saved verdict even after intervening
payment changes, and a conflicting replay does not replace it.

Both arms build with the same caller and observer files. The shared core
supplies neutral, generic identity transport for plain values and typed
outcomes; it does not change guards or impose a designated-current rule.
The exact observer has separate typed history, designated-current and outcome
roles. It reads all four original phases and every wire total; the legacy
smoke source and legacy consumer remain byte-identical to their published
predecessor. Trace output is wired only for the public typed controls. The
JSONL adapter stays muted. Neither model includes persistence, timestamps
from the operating system, concurrency, or external effects as evidence.

## Verified controls and reproducibility

Use the complete official [Linux x86-64 Okkama v0.7.4 distribution][release],
source release commit `ff74aa0aaf2ef922e3928179ca26634ef4c72faf`. Expected
archive SHA-256 `b1d3fcaadaf85dc36bd73bc78ff39e679734f57b3088e0902baf8ad4324150c2`;
the runner validates both extracted executable digests and versions.
The baseline fixture is an exact copy of the original public G01:
SHA-256 `72a4a961709c0844bccf68f1e55ba8c7d65e4726a6fb2ef1208113b83a18feb0`.
The accompanying comparator is copied from the original public case.

```sh
python3 run.py /path/to/okkama-0.7.4-linux-x86_64 /path/to/new-evidence
```

All **16 calibration cells** passed on Linux x86-64: two arms, two
engines (0 = JIT, 1 = interpreter), two wire fixtures and two typed controls.
Sources formatted and checked, each SPB built and verified. For each
fixture/control all four stdout streams were byte-identical and stderr empty.
G01 is **16/16**; the directed partial/full-only control is **10/10**.
The typed refusal explicitly displays the unchanged authorization, successful
full replacement, historical value and independent expiry. Raw input,
stdout, stderr, status, comparator verdicts and command/pin/source manifest
are in the committed-candidate `evidence/` directory.

Supplementary independent cross-check reproducer, with scratch checkouts of
the public predecessor and Δ1 [sources][delta1]:

```sh
sh cross-check.sh /path/to/okkama-0.7.4-linux-x86_64 \
    /path/to/research-repo/implementations/okkama \
    /path/to/research-repo/case-studies/payment/scaffold-delta1 \
    /path/to/research-repo/tooling/payment/payment_oracle.py \
    /path/to/new-cross-check
```

The Python baseline reference agrees with all ten handwritten targeted
expectations. The [original published Okkama G01 candidate][original] also
matches both traces byte-for-byte on both engines. In contrast, the Δ1
successor build takes the fresh 40-unit capture and deliberately fails at
row p02 when evaluated against full-only expectations, on both modes.
This is a sanity check that a passing shared trace does not mask the phase
gap. The original and Δ1 data are extra files in `evidence/`; they are not
included in the core run.py manifest's 16 cells.

This public slice demonstrates a matched baseline candidate for these
controls only. It neither fixes the study eligibility rules nor certifies
anything about unknown requests, alternate implementations or study cases
outside the controls.

[release]: https://github.com/Okkama-lang/okkama/releases/tag/v0.7.4
[original]: https://github.com/Okkama-lang/okkama-research/tree/55813e737e992e68163090d704435d005e76c789/implementations/okkama
[delta1]: https://github.com/Okkama-lang/okkama-research/tree/34ec59372bd73ca0efed04d3fbe66b640bf0d3c4/case-studies/payment/scaffold-delta1
