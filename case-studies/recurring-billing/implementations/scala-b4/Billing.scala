import Domain.*
import Domain.Event.*
import Domain.Operation.*

final class Billing(config: Config, retryOverride: Option[(Int, Int) => Option[Int]] = None):
  private var day = 0
  private var subscriptions = Map.empty[String, Subscription]
  private var invoices = Map.empty[InvoiceId, Invoice]
  private var receipts = Map.empty[(String, String), (Operation, Either[String, Reply])]
  private val afterFailure = retryOverride.getOrElse(config.retry.next)

  def apply(request: Request): Either[String, Reply] =
    request.key.flatMap(receipts.get) match
      case Some((original, receipt)) =>
        if original == request.operation then receipt else Left("key_conflict")
      case None =>
        val receipt =
          try Right(execute(request.operation))
          catch case Rejected(code) => Left(code)
        request.key.foreach(key => receipts += key -> (request.operation, receipt))
        receipt

  private def ensure(predicate: Boolean, code: String): Unit =
    if !predicate then throw Rejected(code)

  private def price(plan: String, on: Int): Price =
    config.catalog.getOrElse(plan, throw Rejected("unknown_plan"))
      .findLast(_.effectiveDay <= on).getOrElse(throw Rejected("plan_not_yet_available"))

  private def sub(id: String, missing: String = "unknown_subscription"): Subscription =
    subscriptions.getOrElse(id, throw Rejected(missing))

  private def invoice(id: InvoiceId, missing: String): Invoice =
    invoices.getOrElse(id, throw Rejected(missing))

  private def openCycle(s: Subscription, on: Int, quote: Price): (Subscription, Event) =
    val cycle = Cycle(on)
    val active = Service.Active(cycle, Vector(Segment(on, s.plan, quote)), None, None)
    (s.copy(service = active), CycleOpened(on, s.id, s.plan, cycle, quote))

  private def persist(s: Subscription, event: Event): Reply =
    subscriptions += s.id -> s
    Reply(Result.SubscriptionView(s), Vector(event))

  private def advance(target: Int): Reply =
    ensure(target >= day, "time_regression")
    val events = Vector.newBuilder[Event]
    def next = subscriptions.valuesIterator.flatMap(s => s.boundary.map((_, s.id)))
      .filter(_._1 <= target).minOption
    var due = next
    while due.nonEmpty do
      val (boundary, id) = due.get
      val s = subscriptions(id)
      s.service match
        case Service.Active(cycle, segments, _, _) =>
          val ends = segments.drop(1).map(_.start) :+ boundary
          val lines = segments.zip(ends).map((segment, end) => Line(segment, end))
          val invoiceId = InvoiceId(id, cycle.start)
          val issued = Invoice(invoiceId, cycle, lines)
          require(!invoices.contains(invoiceId))
          invoices += invoiceId -> issued
          events += InvoiceIssued(boundary, invoiceId, issued.amount)
        case _ => ()
      val reason =
        if s.cancelPending then Some("cancelled")
        else Option.when(boundary + period > horizon)("horizon")
      val (updated, event) = reason match
        case Some(value) =>
          (s.copy(service = Service.Ended(boundary, value), cancelPending = false),
            ServiceEnded(boundary, id, value))
        case None =>
          val renewalPlan = s.service match
            case Service.Active(_, _, _, scheduled) => scheduled.getOrElse(s.plan)
            case _ => s.plan
          openCycle(s.copy(plan = renewalPlan), boundary, price(renewalPlan, boundary))
      subscriptions += id -> updated
      events += event
      due = next
    day = target
    Reply(Result.Day(day), events.result())

  private def execute(operation: Operation): Reply = operation match
    case Advance(target) => advance(target)
    case Start(id, plan, trial) =>
      ensure(!subscriptions.contains(id), "duplicate_subscription")
      val quote = price(plan, day)
      ensure(day + period + (if trial then trialLength else 0) <= horizon, "horizon_exceeded")
      val seed = Subscription(id, plan, Service.Trial(day + trialLength))
      val (started, event) =
        if trial then (seed, TrialStarted(day, id, plan, day + trialLength))
        else openCycle(seed, day, quote)
      persist(started, event)
    case Cancel(id) =>
      val s = sub(id)
      val effective = s.boundary.getOrElse(throw Rejected("invalid_subscription_state"))
      ensure(!s.cancelPending, "already_pending")
      persist(s.copy(cancelPending = true), CancellationScheduled(day, id, effective))
    case Reactivate(id) =>
      val s = sub(id)
      ensure(s.boundary.nonEmpty, "invalid_subscription_state")
      ensure(s.cancelPending, "nothing_pending")
      persist(s.copy(cancelPending = false), CancellationCleared(day, id))
    case Switch(id, plan) =>
      val s = sub(id)
      s.service match
        case Service.Active(cycle, segments, lastSwitch, scheduledPlan) =>
          val opening = day == cycle.start
          ensure(config.revision != Revision.B0 || opening, "invalid_change_day")
          ensure(!lastSwitch.contains(day), "already_switched_today")
          val quote = price(plan, day)
          ensure(plan != s.plan, "same_plan")
          val segment = Segment(day, plan, quote)
          val accrued = if opening then Vector(segment) else segments :+ segment
          val updated = s.copy(plan = plan, service = Service.Active(cycle, accrued, Some(day), scheduledPlan))
          persist(updated, PlanSwitched(day, id, s.plan, plan, quote))
        case _ => throw Rejected("invalid_subscription_state")
    case ScheduleSwitch(id, plan) =>
      val s = sub(id)
      s.service match
        case Service.Active(cycle, segments, lastSwitch, scheduledPlan) =>
          ensure(scheduledPlan.isEmpty, "already_scheduled")
          price(plan, day)
          ensure(plan != s.plan, "same_plan")
          val active = Service.Active(cycle, segments, lastSwitch, Some(plan))
          persist(s.copy(service = active), PlanSwitchScheduled(day, id, plan, cycle.end))
        case _ => throw Rejected("invalid_subscription_state")
    case Collect(id, decision) =>
      val previous = invoice(id, "unknown_invoice")
      ensure(previous.state == InvoiceState.Collectible, "terminal_invoice")
      ensure(previous.nextDue.exists(_ <= day), "not_due")
      ensure(!previous.attempts.lastOption.exists(_.day == day), "already_attempted_today")
      val ordinal = previous.attempts.size + 1
      val due = decision match
        case Decision.Success => None
        case Decision.Failure => afterFailure(ordinal, day).filter(d => day < d && d <= horizon)
      val state = decision match
        case Decision.Success => InvoiceState.Paid
        case Decision.Failure =>
          if due.isDefined then InvoiceState.Collectible else InvoiceState.Exhausted
      val attempt = Attempt(ordinal, day, decision, due)
      val updated = previous.copy(state = state, attempts = previous.attempts :+ attempt)
      invoices += id -> updated
      Reply(Result.InvoiceView(updated), Vector(CollectionAttempted(day, id, attempt, state)))
    case ReadSubscription(id) => Reply(Result.SubscriptionView(sub(id, "not_found")))
    case ReadInvoice(id) => Reply(Result.InvoiceView(invoice(id, "not_found")))
    case ListInvoices(id) =>
      sub(id, "not_found")
      Reply(Result.InvoiceList(invoices.valuesIterator.filter(_.id.subscription == id).toVector.sortBy(_.id.start)))
