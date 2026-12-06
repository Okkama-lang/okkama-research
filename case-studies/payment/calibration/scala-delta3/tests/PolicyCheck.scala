package research.payment

import scala.collection.mutable.ArrayBuffer

object PolicyCheck:
  def main(args: Array[String]): Unit =
    val calls = ArrayBuffer.empty[Long]
    val delegate = RefundPolicy.perRefundLimit(30)
    val spy: RefundPolicy = amount =>
      calls += amount
      delegate.allows(amount)

    type Outcome = Either[Failure, Receipt]
    def command(key: String, mutation: Mutation, at: Long = 1): Write =
      Write("p", key, at, mutation)
    var ledger = Ledger.empty(CaptureMode.Partial, spy)
    def step(write: Write)(check: Outcome => Boolean): Unit =
      val (next, outcome) = ledger.write(write)
      assert(check(outcome), s"$write: $outcome")
      ledger = next
    def failure(reason: Failure)(outcome: Outcome): Boolean = outcome == Left(reason)
    def success(outcome: Outcome): Boolean = outcome.isRight

    val beforeCreation = command("missing", Mutation.Refund(5))
    val premature = command("premature", Mutation.Refund(5))
    step(beforeCreation)(failure(Failure.UnknownPayment))
    step(command("authorize", Mutation.Authorize(100, true)))(success)
    step(premature)(failure(Failure.InvalidState))
    step(command("part", Mutation.Capture(60)))(success)
    step(command("expiry", Mutation.Expire))(failure(Failure.InvalidState))
    step(command("before-full", Mutation.Refund(0)))(failure(Failure.InvalidState))
    step(command("rest", Mutation.Capture(40)))(success)
    step(beforeCreation)(failure(Failure.UnknownPayment))
    step(premature)(failure(Failure.InvalidState))
    step(command("zero", Mutation.Refund(0)))(failure(Failure.InvalidAmount))
    step(command("oversize", Mutation.Refund(101)))(failure(Failure.ExceedsRemaining))
    assert(calls.isEmpty)

    val denied = command("denied", Mutation.Refund(31))
    val allowed = command("allowed", Mutation.Refund(30))
    step(denied)(failure(Failure.PolicyDenied))
    step(allowed)(success)
    step(denied)(failure(Failure.PolicyDenied))
    step(denied.copy(at = 2))(failure(Failure.KeyConflict))
    step(allowed)(success)
    step(allowed.copy(mutation = Mutation.Refund(1)))(failure(Failure.KeyConflict))
    step(command("over-now", Mutation.Refund(71)))(failure(Failure.ExceedsRemaining))
    assert(calls.toVector == Vector(31L, 30L))
    assert(ledger.summary("p") == Right(Summary("p", "partially_refunded", 100, 100, 30)))
    assert(ledger.timeline("p").exists(_.map(_.key) == Vector("allowed", "authorize", "part", "rest")))

    val (baseline, authorized) =
      Ledger.empty(CaptureMode.FullOnly, spy).write(command("authorize", Mutation.Authorize(100, true)))
    assert(authorized.isRight)
    val (unchanged, rejected) = baseline.write(command("small", Mutation.Capture(40)))
    assert(rejected == Left(Failure.PartialNotSupported))
    assert(unchanged.summary("p") == Right(Summary("p", "authorized", 100, 0, 0)))
    assert(calls.toVector == Vector(31L, 30L))
    println("PASS: typed guard order, exact/conflicting replay, no extra posts, baseline partial refusal")
