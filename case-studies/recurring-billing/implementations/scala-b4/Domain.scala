object Domain:
  val horizon = 10000
  val period = 30
  val trialLength = 5

  enum Revision:
    case B0, B1, B2, B3, B4

  enum Retry:
    case Single, Retry2, Retry3
    def next(ordinal: Int, day: Int): Option[Int] =
      this match
        case Retry2 if ordinal == 1 => Some(day + 1)
        case Retry3 if ordinal <= 2 => Some(day + ordinal)
        case _ => None

  enum Decision:
    case Success, Failure

  enum InvoiceState:
    case Collectible, Paid, Exhausted

  case class InvoiceId(subscription: String, start: Int)
  case class Price(version: String, effectiveDay: Int, units: Int)
  case class Cycle(start: Int):
    def end: Int = start + period
  case class Segment(start: Int, plan: String, price: Price)
  case class Line(segment: Segment, end: Int):
    def numerator: Long = segment.price.units.toLong * (end - segment.start)

  enum Service:
    case Trial(end: Int)
    case Active(cycle: Cycle, segments: Vector[Segment], lastSwitch: Option[Int], scheduledPlan: Option[String])
    case Ended(day: Int, reason: String)

  case class Subscription(id: String, plan: String, service: Service, cancelPending: Boolean = false):
    def boundary: Option[Int] = service match
      case Service.Trial(end) => Some(end)
      case Service.Active(cycle, _, _, _) => Some(cycle.end)
      case Service.Ended(_, _) => None

  case class Attempt(ordinal: Int, day: Int, decision: Decision, nextDue: Option[Int])
  case class Invoice(
    id: InvoiceId,
    cycle: Cycle,
    lines: Vector[Line],
    state: InvoiceState = InvoiceState.Collectible,
    attempts: Vector[Attempt] = Vector.empty
  ):
    val amount: Long = (lines.map(_.numerator).sum + period / 2) / period
    def nextDue: Option[Int] = attempts.lastOption match
      case None => Some(cycle.end)
      case Some(attempt) => attempt.nextDue

  case class Config(revision: Revision, retry: Retry, catalog: Map[String, Vector[Price]])

  enum Operation:
    case Advance(day: Int)
    case Start(id: String, plan: String, trial: Boolean)
    case Cancel(id: String)
    case Reactivate(id: String)
    case Switch(id: String, plan: String)
    case ScheduleSwitch(id: String, plan: String)
    case Collect(id: InvoiceId, decision: Decision)
    case ReadSubscription(id: String)
    case ReadInvoice(id: InvoiceId)
    case ListInvoices(id: String)

  case class Request(step: String, tag: String, key: Option[(String, String)], operation: Operation)

  enum Result:
    case Day(value: Int)
    case SubscriptionView(value: Subscription)
    case InvoiceView(value: Invoice)
    case InvoiceList(values: Vector[Invoice])

  enum Event:
    case TrialStarted(day: Int, id: String, plan: String, trialEnd: Int)
    case CycleOpened(day: Int, id: String, plan: String, cycle: Cycle, price: Price)
    case ServiceEnded(day: Int, id: String, reason: String)
    case InvoiceIssued(day: Int, id: InvoiceId, amount: Long)
    case CancellationScheduled(day: Int, id: String, effective: Int)
    case CancellationCleared(day: Int, id: String)
    case PlanSwitched(day: Int, id: String, prior: String, plan: String, price: Price)
    case PlanSwitchScheduled(day: Int, id: String, plan: String, effectiveDay: Int)
    case CollectionAttempted(day: Int, id: InvoiceId, attempt: Attempt, state: InvoiceState)

  case class Reply(result: Result, events: Vector[Event] = Vector.empty)
  case class Rejected(code: String) extends RuntimeException(code)
