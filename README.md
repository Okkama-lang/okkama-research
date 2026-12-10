# Okkama Research & Evidence

A public record of what Okkama's language mechanisms actually guarantee and how they affect the evolution of backend programs. We publish equivalent, negative, and inconclusive findings alongside favorable ones. This repository is independent of the language's release gates.

## In progress: Payment Evolution Pilot

One synthetic in-memory ledger, one language-independent specification and test oracle, and five baseline implementations: Okkama, Java, Rust, Scala 3, and Go. The planned changes are partial capture/refund, replacement of stored totals with a journal, and refund-policy substitution. Successors and caps will also be studied separately against matching Okkama encodings.

The five implementations and public calibration are available. No primary scored study or comparative performance result has been reported. Before collecting data, we will publish the fixed contract, hypotheses, metrics, exclusion rules, and reproducibility manifest. The oracle will distinguish observable order and tie-breaks from incidental internal ordering, retaining original traces.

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
- [Payment pilot calibration report](papers/payment-evolution-pilot.md)
- [Reports and publication criteria](papers/)
