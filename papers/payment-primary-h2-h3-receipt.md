# Primary payment study: verification receipt

This receipt documents internal verification; the complete raw bundle is not
public and the checks below do not represent outside replication.

| Evidence | Value |
| --- | --- |
| F0 publication | fa5bf27f4fd0d0f627390963ecf97e61a5aeb445 |
| F0 SHA-256 | 0427b43d0037982c6cd6fc866c9c856ea2120aeb0814ec8d51a2a3edadcd75bf |
| F1 publication | 2a983e4d5338f5216894d42eb14b8a98f27fc245 |
| F1 SHA-256 | 809cc61f1a6f8b1bb66e1bab7452d73e7a31e4833411d01a21ad5ef63fd7b61f |
| Linux x86-64 0.7.4 distribution SHA-256 | b1d3fcaadaf85dc36bd73bc78ff39e679734f57b3088e0902baf8ad4324150c2 |
| Primary observation record SHA-256 | b730558191a8c5d9088b6ca6ea7166a3a57a7a12db0d18724af97c635d2f6ba1 |
| Independent second tally SHA-256 | 05e24bcc7fa8c709809fa4c6ce49f6cbda9e44d7c732945d658365811ec74489 |
| Scoped clean replication SHA-256 | 55152fc082a7f370c8252b08ed7a8842b952bc83cd24e0e8da65b85b120df172 |
| Retained reproduction bundle SHA-256 | 226f7aa9a8f79a989ef2b2e394917596840485990c8aa04f2e769ea075653224 |

The evaluator verified the packet commitments after the respective gates.
An independent internal AI reviewer re-tallied the observed dispositions from
raw evidence before reading the evaluator tally and matched the two engine
records and frozen control results. A separate clean-directory replay of h2-01
matched all 30 scoped compiler, bytecode and execution artifacts. The
coordinator then verified the retained reproduction bundle and replayed all
248 primary check/build/verify/run/comparator commands with the pinned official
toolchain; every recorded output, diagnostic and exit status matched. The
255-command evidence inventory includes seven prerequisite commands not
counted in that replay. No timing endpoint, participant data, extra primary
run or result substitution.
