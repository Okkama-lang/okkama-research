package research.payment

enum CaptureMode:
  case FullOnly, Partial

object Composition:
  private def trace(delegate: RefundPolicy): RefundPolicy = amount =>
    System.err.println(s"refund-policy $amount")
    delegate.allows(amount)

  def main(args: Array[String]): Unit =
    require(args.length == 2 || (args.length == 3 && args(2) == "--trace-policy"),
      "usage: Composition <baseline|allow-eligible|per-refund-limit> <input.jsonl> [--trace-policy]")
    val (mode, policy) = args(0) match
      case "baseline" => (CaptureMode.FullOnly, RefundPolicy.allowEligible)
      case "allow-eligible" => (CaptureMode.Partial, RefundPolicy.allowEligible)
      case "per-refund-limit" => (CaptureMode.Partial, RefundPolicy.perRefundLimit(30))
      case other => throw IllegalArgumentException(s"unknown composition: $other")
    val selected = if args.length == 3 then trace(policy) else policy
    Main.run(args(1), Ledger.empty(mode, selected))
