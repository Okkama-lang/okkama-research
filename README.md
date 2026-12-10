# Okkama Research & Evidence

A public record of what Okkama's language mechanisms actually guarantee and how they affect the evolution of backend programs. We publish equivalent, negative, and inconclusive findings alongside favorable ones. This repository is independent of the language's release gates.

## First programme report

- [Research synthesis](papers/research-synthesis.md) · [Русский отчёт](papers/research-synthesis.ru.md)
- [Semantics catalogue](semantic-safety/) and [methods audit](methodology/closeout-evidence-audit.md)
- [Independent serial reservation](case-studies/serial-reservation/) and [typed role substitution](case-studies/role-provider-substitution/)
- [Strict cap follow-up](https://github.com/Okkama-lang/okkama-research/blob/c81d3665256fd06c2a98e8c5338877d7bc1215b0/case-studies/payment/h3-refactor-followup/README.md)
- [Four-language recurring billing](https://github.com/Okkama-lang/okkama-research/blob/c7b0457c36d3e6f56a0efbe4b49e66106d29280d/case-studies/recurring-billing/b4-results.md)

Developer and comparative runtime measurements are not included in this report.

## Payment Evolution Pilot

One synthetic in-memory ledger, one language-independent specification and test oracle, and five baseline implementations: Okkama, Java, Rust, Scala 3, and Go. The planned changes are partial capture/refund, replacement of stored totals with a journal, and refund-policy substitution. Successors and caps will also be studied separately against matching Okkama encodings.

The five baseline implementations and public calibration are available. The first primary H2/H3 study is reported with its registered protocol and verification receipt. Its scope is a paired comparison of Okkama mechanisms in one ledger; no comparative performance results are reported.

- [Research epic and task map](https://github.com/Okkama-lang/okkama/issues/1369)
- [Research milestone](https://github.com/Okkama-lang/okkama/milestone/38)
- [Language-neutral specification](https://github.com/Okkama-lang/okkama/issues/1379) (in preparation)
- [Reference implementation scope](https://github.com/Okkama-lang/okkama/issues/1377)

- [Draft pilot protocol](methodology/payment-evolution-pilot.md)
- [Oracle calibration fixtures](case-studies/payment/fixtures/)

- [Programme roadmap: all stages and acceptance gates](ROADMAP.md)
- [Code in five languages](implementations/)
- [Calibration source and results](case-studies/payment/calibration/)
- [Preregistration candidate](methodology/payment-pilot-preregistration.md)
- [Primary successor and cap study](papers/payment-primary-h2-h3.md)
- [Payment pilot calibration report](papers/payment-evolution-pilot.md)
- [Reports and publication criteria](papers/)
