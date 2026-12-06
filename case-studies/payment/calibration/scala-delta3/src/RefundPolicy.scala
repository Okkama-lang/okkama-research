package research.payment

/** A policy receives only the amount of an already eligible refund. */
trait RefundPolicy:
  def allows(amount: Long): Boolean

object RefundPolicy:
  val allowEligible: RefundPolicy = _ => true

  def perRefundLimit(limit: Long): RefundPolicy = amount => amount <= limit
