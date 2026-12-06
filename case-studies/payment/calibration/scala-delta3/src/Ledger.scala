package research.payment

enum Mutation:
  case Authorize(amount: Long, approved: Boolean)
  case Capture(amount: Long)
  case Expire
  case Refund(amount: Long)

enum State(val label: String):
  case Authorized(limit: Long) extends State("authorized")
  case Declined extends State("declined")
  case PartiallyCaptured(limit: Long, taken: Long) extends State("partially_captured")
  case PartiallyRefunded(total: Long, returned: Long) extends State("partially_refunded")
  case Refunded(total: Long) extends State("refunded")
  case Captured(total: Long) extends State("captured")
  case Expired(limit: Long) extends State("expired")

  def authorized: Long = this match
    case Authorized(limit) => limit
    case Declined => 0
    case PartiallyCaptured(limit, _) => limit
    case PartiallyRefunded(total, _) => total
    case Refunded(total) => total
    case Captured(total) => total
    case Expired(limit) => limit

  def captured: Long = this match
    case PartiallyCaptured(_, taken) => taken
    case PartiallyRefunded(total, _) => total
    case Refunded(total) => total
    case Captured(total) => total
    case _ => 0

  def refunded: Long = this match
    case PartiallyRefunded(_, returned) => returned
    case Refunded(total) => total
    case _ => 0

enum Failure(val code: String):
  case AlreadyExists extends Failure("already_exists")
  case UnknownPayment extends Failure("unknown_payment")
  case InvalidState extends Failure("invalid_state")
  case InvalidAmount extends Failure("invalid_amount")
  case ExceedsRemaining extends Failure("exceeds_remaining")
  case PartialNotSupported extends Failure("partial_not_supported")
  case PolicyDenied extends Failure("policy_denied")
  case KeyConflict extends Failure("key_conflict")

final case class Write(payment: String, key: String, at: Long, mutation: Mutation)
final case class Event(key: String, kind: String, at: Long, amount: Long)
final case class Receipt(payment: String, kind: String, amount: Option[Long])
final case class Summary(payment: String, state: String, authorized: Long, captured: Long, refunded: Long)

final case class Payment private (state: State, events: Vector[Event]):
  def summary(id: String): Summary =
    Summary(id, state.label, state.authorized, state.captured, state.refunded)

  def timeline: Vector[Event] = events.sortBy(e => (e.at, e.key))

  def evolve(write: Write, captureMode: CaptureMode, refundPolicy: RefundPolicy): Either[Failure, Payment.Applied] =
    def capture(limit: Long, captured: Long, amount: Long): Either[Failure, Payment.Applied] =
      val remaining = limit - captured
      if amount <= 0 then Left(Failure.InvalidAmount)
      else if amount > remaining then Left(Failure.ExceedsRemaining)
      else if captureMode == CaptureMode.FullOnly && amount < remaining then Left(Failure.PartialNotSupported)
      else
        val total = captured + amount
        val next = if total == limit then State.Captured(total) else State.PartiallyCaptured(limit, total)
        Right(Payment.post(events, write, next, "captured", amount, Some(amount)))

    def refund(captured: Long, refunded: Long, amount: Long): Either[Failure, Payment.Applied] =
      if amount <= 0 then Left(Failure.InvalidAmount)
      else if amount > captured - refunded then Left(Failure.ExceedsRemaining)
      else if !refundPolicy.allows(amount) then Left(Failure.PolicyDenied)
      else
        val total = refunded + amount
        val next = if total == captured then State.Refunded(total) else State.PartiallyRefunded(captured, total)
        Right(Payment.post(events, write, next, "refunded", amount, Some(amount)))

    (state, write.mutation) match
      case (_, Mutation.Authorize(_, _)) => Left(Failure.AlreadyExists)
      case (State.Authorized(limit), Mutation.Capture(amount)) => capture(limit, 0, amount)
      case (State.PartiallyCaptured(limit, taken), Mutation.Capture(amount)) => capture(limit, taken, amount)
      case (State.Authorized(limit), Mutation.Expire) =>
        Right(Payment.post(events, write, State.Expired(limit), "expired", 0, None))
      case (State.Captured(total), Mutation.Refund(amount)) => refund(total, 0, amount)
      case (State.PartiallyRefunded(total, returned), Mutation.Refund(amount)) => refund(total, returned, amount)
      case _ => Left(Failure.InvalidState)

object Payment:
  final case class Applied(payment: Payment, receipt: Receipt)

  private def post(
      events: Vector[Event], write: Write, state: State, kind: String, amount: Long, applied: Option[Long]
  ): Applied =
    val event = Event(write.key, kind, write.at, amount)
    Applied(Payment(state, events :+ event), Receipt(write.payment, kind, applied))

  def start(write: Write): Either[Failure, Applied] = write.mutation match
    case Mutation.Authorize(amount, approved) =>
      if amount <= 0 then Left(Failure.InvalidAmount)
      else
        val state = if approved then State.Authorized(amount) else State.Declined
        Right(post(Vector.empty, write, state, state.label, amount, None))
    case _ => Left(Failure.UnknownPayment)

final case class Ledger private (
    private val captureMode: CaptureMode,
    private val refundPolicy: RefundPolicy,
    private val payments: Map[String, Payment],
    private val history: Map[(String, String), (Write, Either[Failure, Receipt])]
):
  def write(command: Write): (Ledger, Either[Failure, Receipt]) =
    val identity = (command.payment, command.key)
    history.get(identity) match
      case Some((previous, outcome)) if previous == command => (this, outcome)
      case Some(_) => (this, Left(Failure.KeyConflict))
      case None =>
        val change = payments.get(command.payment) match
          case Some(payment) => payment.evolve(command, captureMode, refundPolicy)
          case None => Payment.start(command)
        val outcome = change.map(_.receipt)
        val nextPayments = change match
          case Right(applied) => payments.updated(command.payment, applied.payment)
          case Left(_) => payments
        (copy(payments = nextPayments, history = history.updated(identity, (command, outcome))), outcome)

  def summary(id: String): Either[Failure, Summary] =
    payments.get(id).map(_.summary(id)).toRight(Failure.UnknownPayment)

  def timeline(id: String): Either[Failure, Vector[Event]] =
    payments.get(id).map(_.timeline).toRight(Failure.UnknownPayment)

  def summaries: Vector[Summary] =
    payments.iterator.map((id, payment) => payment.summary(id)).toVector

object Ledger:
  def empty(captureMode: CaptureMode, refundPolicy: RefundPolicy): Ledger =
    Ledger(captureMode, refundPolicy, Map.empty, Map.empty)
