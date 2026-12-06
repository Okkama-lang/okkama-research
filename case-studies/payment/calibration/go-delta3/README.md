# Go Δ3 calibration · policy at composition

Unscored Go comparator for the public Δ3 refund policy substitution. It is
based on the published Go Δ1 adapter at
[`06b8b34a`](https://github.com/Okkama-lang/okkama-research/tree/06b8b34a7d510675f64c4c9eac856d78af0ad66d/case-studies/payment/calibration/go-delta1),
not a reimplementation of any Okkama candidate.

A Go function value is the policy seam: `type refundPolicy func(amount int64)
bool`. The amount is the only input; neither policy sees a ledger or can
change it. The CLI composition (`cli.go`) selects `allow-eligible` by default
or `per-refund-limit` with limit 30. Both run the same engine and JSONL
consumer, with identical build flags and candidate executable. Changing
the selection does not require editing the engine, policy API, or consumer.
Introducing the seam initially **does** touch the engine, constructor and
entry point relative to Δ1; setup and substitution must not be conflated.

The engine handles key lookup first; normal state, positive amount and
remaining-balance checks next; only a fresh eligible refund calls the selected
policy. The engine records successful and rejected outcomes under the retry
key. Changed payloads hit key conflicts before policy, and a rejected
refund does not append an event. A test-only wrapper confirms that only
amounts `[31, 30]` trigger calls in both trace variants, including checks
that cached success, policy rejection, ordinary domain rejections and a
key conflict do not make further calls. The engine does not prescribe that
all possible injected functions in Go are pure; the two supplied
implementations are pure, and the spy is test-only.

## Reproduce

From the repository root with Go 1.25.0 linux/amd64 and Python 3 on PATH,
after adding this folder at `case-studies/payment/calibration/go-delta3/`:

```sh
sh case-studies/payment/calibration/go-delta3/verify.sh
```

The [official Go 1.25.0 Linux x86-64 archive](https://go.dev/dl/go1.25.0.linux-amd64.tar.gz)
was verified at SHA-256
`2852af0cb20a13139b3448992e69b868e50ed0f8a1e5940ee1de9e19a123b613`. The
script uses `GOTOOLCHAIN=local CGO_ENABLED=0 GOPROXY=off GOSUMDB=off`,
Go's standard library only, the original public comparator, fresh build
artifacts and no network at execution.

| Case | Verified outcome |
| --- | --- |
| Public G02 | Parent and successor adapter pass 15/15; default and explicit allow output byte-identical to old executable. |
| Public G03, allow | 11/11; 31 and 30 both accepted, final refunded amount 61. |
| Public G03, limit | 11/11 on byte-identical input; 31 rejected forever for that exact key, 30 accepted, final refunded amount 30. |
| Unit checks | Inherited Δ1 test plus policy boundary/configuration tests, guard precedence and replay/policy call-count checks pass. |
| Invalid configuration | Exit 2 without a ledger response; does not silently change policy. |

Raw stdout SHA-256:
- G02 parent, default, explicit allow:
  `16cbb49295f22e1baf40e8133a55120bbf3e2ca152fd8108754f8757b634a260`.
- G03 allow:
  `73dbb00b9de22893e4927dd715a69407de91ee6d503baed2b74dccdb26c6e21a`.
- G03 limit:
  `04c4a45ecd1b9860a1098b33e6aebca43ce9efccf17dae1a01ab1010557ca41c`.

This exercise gives one idiomatic Go alternative with zero edits outside
composition at policy selection; it does not demonstrate a language-wide
guarantee, general maintainability, timing or a comparative result.
