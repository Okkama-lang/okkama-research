# Errors by Construction · executable catalogue

Scope: three ordinary language-rule examples. These examples show that a
particular source program was rejected by the pinned checker before execution.
They are **not** predictions of defect frequency, proofs of soundness, or
evidence that Okkama alone provides the checked guarantees. Every rule has a
passing control and a Java equivalent checked under the same test design.
Neither tied guarantees nor known limits are omitted.

## EC-01 · Passing a float as an integer argument

**Classification:** statically excluded in this case.  
**Defect:** the caller passes a floating-point amount to an action whose
argument is integer units, without saying how to convert it. [Rejected Okkama
source](cases/conversion-bad.ok) calls `units(2.0)`; the compiler sees a
`float`, not an `int`, regardless of the fact that the literal has no
fractional part. Exact Okkama checker stderr, exit 1:

```text
cases/conversion-bad.ok:14:22: semantic error: No action "units" on object "Amount" accepts (float)
Available: units(value is int)
```

[Control](cases/conversion-good.ok) calls `units(2.0.int())` and prints
`2`. [The pinned reference](https://github.com/Okkama-lang/okkama/blob/ff74aa0aaf2ef922e3928179ca26634ef4c72faf/docs/agents/language.md#L975-L983)
documents named conversions and truncation toward zero. The language still
allows an explicitly chosen conversion to lose precision: this is not
validation of a money amount or protection from every numerical error.

[Java negative](comparators/conversion-bad.java) likewise rejects passing
a `double` to an `int` method parameter; [its control](comparators/conversion-good.java)
prints `2` with an explicit cast. ECJ: “The method units(int) in the type
Example is not applicable for the arguments (double)”. This instance is parity,
not a claim that Java forbids implicit widening; see [JLS 21 §5.3](https://docs.oracle.com/javase/specs/jls/se21/html/jls-5.html#jls-5.3).

## EC-02 · Reassigning an immutable field in an ordinary action

**Classification:** statically excluded in this case.  
**Defect:** an ordinary increment calculation is accidentally written as a
mutation of the existing receiver's field. [Rejected Okkama
source](cases/immutable-bad.ok) assigns to `self.value` in an ordinary
`increment` action. Exact checker stderr, exit 1:

```text
cases/immutable-bad.ok:11:9: semantic error: Fields can be bound only in constructors
```

[Control](cases/immutable-good.ok) returns `value + 1` instead and prints
`3`. The control computes a number, not an updated object. Ordinary actions
cannot reassign this field; a constructor can initialize it, and a successor
can produce a separate updated value. The case is about assignment to this
field, not deep immutability of all resources reachable through an object,
effect freedom, or the absence of shared state. See the [pinned Okkama
reference](https://github.com/Okkama-lang/okkama/blob/ff74aa0aaf2ef922e3928179ca26634ef4c72faf/docs/agents/language.md).

[Java negative](comparators/immutable-bad.java) uses a record component
field and rejects the same assignment; [its control](comparators/immutable-good.java)
prints `3`. ECJ: “The final field Example.Counter.value cannot be assigned”.
This is parity when Java chooses a record; it does not mean all Java fields
are final or that final references make the referenced objects immutable. See
[JLS 21 §8.10.3](https://docs.oracle.com/javase/specs/jls/se21/html/jls-8.html#jls-8.10.3).

## EC-03 · Forgetting an enum variant in a value-producing match

**Classification:** statically excluded in this case.  
**Defect:** computing an integer from `Delivery` with only the `queued`
case, despite the enum also allowing `sent`. [Rejected Okkama
source](cases/match-bad.ok) uses the match as the action's result. Exact checker
stderr, exit 1:

```text
cases/match-bad.ok:11:9: semantic error: match over enum `Delivery` does not cover sent, so it has no value here; add the cases or an `else` branch
```

[Control](cases/match-good.ok) adds the `sent` arm and prints `1`. The
checker requires a value for every alternative here; an `else` may cover
remaining cases, so this does not prove that the branch logic is correct
or that future variants will get bespoke handling. This test does not
generalize to matches in every syntactic context. See the [pinned language
reference diagnostics](https://github.com/Okkama-lang/okkama/blob/ff74aa0aaf2ef922e3928179ca26634ef4c72faf/docs/agents/language.md#L1044-L1055).

[Java negative](comparators/match-bad.java) uses a value-producing enum
switch expression. ECJ: “A Switch expression should cover all possible values”.
[Adding the missing arm](comparators/match-good.java) prints `1`. This is
parity for switch **expressions**, not a claim about all Java switch
statements. See [JLS 21 §15.28.1](https://docs.oracle.com/javase/specs/jls/se21/html/jls-15.html#jls-15.28.1).

## Reproduce

From this directory on Linux x86-64 with Bash, standard GNU tools, and
`okkama` and `sparrow` from the official [Okkama v0.7.4
release](https://github.com/Okkama-lang/okkama/releases/tag/v0.7.4) on PATH:

```sh
bash verify.sh
# Optional verified Java equivalents (requires Java 21):
bash verify.sh /absolute/path/to/ecj-3.39.0.jar
```

[verify.sh](verify.sh) checks exact Linux x86-64 binary/JAR digests, formatting,
bytecode validation and exact stdout on both Sparrow execution modes. It checks
a single targeted diagnostic for each rejected program and requires exit 1 for
the Okkama negatives; Java compares the ECJ compiler exit and diagnostic text,
not the absolute path in ECJ stderr. The JAR can be obtained from [Maven
Central](https://repo.maven.apache.org/maven2/org/eclipse/jdt/ecj/3.39.0/).
The verified tools were Okkama/Sparrow 0.7.4 at
`ff74aa0aaf2ef922e3928179ca26634ef4c72faf`, ECJ 3.39.0 targeting Java 21
(`--release 21 -proc:none`), and OpenJDK
`21.0.13.1+2-1-deb13u1-Debian`, Linux x86-64. No javac, Rust, Scala or Go
comparison was run for these entries; Java is one verified equivalent, not
an exhaustive language survey. No scored H2/H3 fixture was used.

### Follow-up

[Alias and collection update controls EC-04 through EC-06](aliasing/).
