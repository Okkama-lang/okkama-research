package research.payment

enum Mutation:
  case Authorize(amount: Long, approved: Boolean)
  case Capture(amount: Long)
  case Expire

enum State(val label: String):
  case Authorized(limit: Long) extends State("authorized")
  case Declined extends State("declined")
  case Captured(total: Long) extends State("captured")
  case Expired(limit: Long) extends State("expired")

  def authorized: Long = this match
    case Authorized(limit) => limit
    case Declined => 0
    case Captured(total) => total
    case Expired(limit) => limit

  def captured: Long = this match
    case Captured(total) => total
    case _ => 0

enum Failure(val code: String):
  case AlreadyExists extends Failure("already_exists")
  case UnknownPayment extends Failure("unknown_payment")
  case InvalidState extends Failure("invalid_state")
  case InvalidAmount extends Failure("invalid_amount")
  case ExceedsRemaining extends Failure("exceeds_remaining")
  case PartialNotSupported extends Failure("partial_not_supported")
  case KeyConflict extends Failure("key_conflict")

final case class Write(payment: String, key: String, at: Long, mutation: Mutation)
final case class Event(key: String, kind: String, at: Long, amount: Long)
final case class Receipt(payment: String, kind: String, amount: Option[Long])
final case class Summary(payment: String, state: String, authorized: Long, captured: Long, refunded: Long)

final case class Payment private (state: State, events: Vector[Event]):
  def summary(id: String): Summary =
    Summary(id, state.label, state.authorized, state.captured, 0)

  def timeline: Vector[Event] = events.sortBy(e => (e.at, e.key))

  def evolve(write: Write): Either[Failure, Payment.Applied] =
    (state, write.mutation) match
      case (_, Mutation.Authorize(_, _)) => Left(Failure.AlreadyExists)
      case (State.Authorized(limit), Mutation.Capture(amount)) =>
        if amount <= 0 then Left(Failure.InvalidAmount)
        else if amount > limit then Left(Failure.ExceedsRemaining)
        else if amount < limit then Left(Failure.PartialNotSupported)
        else Right(Payment.post(events, write, State.Captured(amount), amount, Some(amount)))
      case (State.Authorized(limit), Mutation.Expire) =>
        Right(Payment.post(events, write, State.Expired(limit), 0, None))
      case _ => Left(Failure.InvalidState)

object Payment:
  final case class Applied(payment: Payment, receipt: Receipt)

  private def post(
      events: Vector[Event], write: Write, state: State, amount: Long, applied: Option[Long]
  ): Applied =
    val event = Event(write.key, state.label, write.at, amount)
    Applied(Payment(state, events :+ event), Receipt(write.payment, state.label, applied))

  def start(write: Write): Either[Failure, Applied] = write.mutation match
    case Mutation.Authorize(amount, approved) =>
      if amount <= 0 then Left(Failure.InvalidAmount)
      else
        val state = if approved then State.Authorized(amount) else State.Declined
        Right(post(Vector.empty, write, state, amount, None))
    case _ => Left(Failure.UnknownPayment)

final case class Ledger private (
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
          case Some(payment) => payment.evolve(command)
          case None => Payment.start(command)
        val outcome = change.map(_.receipt)
        val nextPayments = change match
          case Right(applied) => payments.updated(command.payment, applied.payment)
          case Left(_) => payments
        (Ledger(nextPayments, history.updated(identity, (command, outcome))), outcome)

  def summary(id: String): Either[Failure, Summary] =
    payments.get(id).map(_.summary(id)).toRight(Failure.UnknownPayment)

  def timeline(id: String): Either[Failure, Vector[Event]] =
    payments.get(id).map(_.timeline).toRight(Failure.UnknownPayment)

  def summaries: Vector[Summary] =
    payments.iterator.map((id, payment) => payment.summary(id)).toVector

object Ledger:
  val empty: Ledger = Ledger(Map.empty, Map.empty)
