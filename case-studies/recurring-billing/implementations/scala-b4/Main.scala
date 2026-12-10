//> using scala "3.3.7"
//> using dep "com.fasterxml.jackson.core:jackson-databind:2.18.3"

import Domain.*
import Domain.Operation.*
import com.fasterxml.jackson.core.JsonParser
import com.fasterxml.jackson.databind.{JsonNode, ObjectMapper, DeserializationFeature}
import com.fasterxml.jackson.databind.node.{JsonNodeFactory as J, ObjectNode}
import java.nio.file.{Files, Path}
import scala.jdk.CollectionConverters.*
import scala.util.control.NonFatal

object Wire:
  val mapper = new ObjectMapper()
    .enable(JsonParser.Feature.STRICT_DUPLICATE_DETECTION)
    .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS)

  def parse(text: String): JsonNode = mapper.readTree(text)

  def fields(node: JsonNode, names: String*): Unit =
    require(node.isObject && node.fieldNames().asScala.toSet == names.toSet,
      s"expected fields: ${names.mkString(",")}")
  def ident(node: JsonNode): String =
    require(node.isTextual && node.textValue().matches("[a-z0-9_-]{1,64}"), "invalid identifier")
    node.textValue()
  def int(node: JsonNode, min: Int = 0, max: Int = horizon): Int =
    require(node.isIntegralNumber && node.canConvertToInt && (min to max).contains(node.intValue()),
      "integer out of bounds")
    node.intValue()
  def bool(node: JsonNode): Boolean =
    require(node.isBoolean, "expected Boolean")
    node.booleanValue()
  def list(node: JsonNode): Vector[JsonNode] =
    require(node.isArray && node.size() > 0, "expected nonempty array")
    node.elements().asScala.toVector

  def readConfig(node: JsonNode): Config =
    fields(node, "revision", "retry_policy", "catalog")
    val revision = Revision.valueOf(ident(node.get("revision")).toUpperCase(java.util.Locale.ROOT))
    val historicalCatalog = revision == Revision.B3 || revision == Revision.B4
    val retry = ident(node.get("retry_policy")) match
      case "single" if revision == Revision.B0 || revision == Revision.B1 => Retry.Single
      case "retry2" if revision == Revision.B2 || historicalCatalog => Retry.Retry2
      case "retry3" if revision == Revision.B2 || historicalCatalog => Retry.Retry3
      case _ => throw IllegalArgumentException("invalid retry policy for revision")
    val catalog = list(node.get("catalog")).map { entry =>
      fields(entry, "plan", "versions")
      val plan = ident(entry.get("plan"))
      val versions = list(entry.get("versions")).map { row =>
        fields(row, "version", "effective_day", "unit_price")
        Price(ident(row.get("version")), int(row.get("effective_day")), int(row.get("unit_price"), 1, 1000000000))
      }
      val days = versions.map(_.effectiveDay)
      require(days == days.distinct.sorted && versions.map(_.version).distinct.size == versions.size,
        "catalog version uniqueness/order")
      require(historicalCatalog || days == Vector(0), "required one day-zero version")
      plan -> versions
    }
    val plans = catalog.map(_._1)
    require(plans == plans.distinct.sorted, "catalog plan order")
    Config(revision, retry, catalog.toMap)

  private val argumentFields = Map(
    "advance" -> Vector("day"),
    "start" -> Vector("subscription_id", "plan", "trial"),
    "cancel" -> Vector("subscription_id"),
    "reactivate" -> Vector("subscription_id"),
    "switch" -> Vector("subscription_id", "plan"),
    "schedule_switch" -> Vector("subscription_id", "plan"),
    "attempt" -> Vector("invoice_id", "decision"),
    "read_subscription" -> Vector("subscription_id"),
    "read_invoice" -> Vector("invoice_id"),
    "list_invoices" -> Vector("subscription_id")
  )
  private val reads = Set("read_subscription", "read_invoice", "list_invoices")

  def readRequest(node: JsonNode, revision: Revision): Request =
    require(node.isObject && node.has("op"), "expected command object with op")
    val tag = ident(node.get("op"))
    require(tag != "schedule_switch" || revision == Revision.B4, "unknown operation")
    val args = argumentFields.getOrElse(tag, throw IllegalArgumentException("unknown operation"))
    val envelope = if reads(tag) then Vector("step", "op") else Vector("step", "op", "client_id", "key")
    fields(node, (envelope ++ args)*)
    def id = ident(node.get("subscription_id"))
    def plan = ident(node.get("plan"))
    def invoiceId =
      val value = node.get("invoice_id")
      fields(value, "subscription_id", "cycle_start_day")
      InvoiceId(ident(value.get("subscription_id")), int(value.get("cycle_start_day")))
    val operation = tag match
      case "advance" => Advance(int(node.get("day")))
      case "start" => Start(id, plan, bool(node.get("trial")))
      case "cancel" => Cancel(id)
      case "reactivate" => Reactivate(id)
      case "switch" => Switch(id, plan)
      case "schedule_switch" => ScheduleSwitch(id, plan)
      case "attempt" =>
        val decision = ident(node.get("decision")) match
          case "success" => Decision.Success
          case "failure" => Decision.Failure
          case _ => throw IllegalArgumentException("invalid decision")
        Collect(invoiceId, decision)
      case "read_subscription" => ReadSubscription(id)
      case "read_invoice" => ReadInvoice(invoiceId)
      case "list_invoices" => ListInvoices(id)
    val key = Option.unless(reads(tag))(ident(node.get("client_id")) -> ident(node.get("key")))
    Request(ident(node.get("step")), tag, key, operation)

  private def obj(fields: (String, JsonNode)*): ObjectNode =
    val node = J.instance.objectNode()
    fields.foreach((key, value) => node.set[JsonNode](key, value))
    node
  private def str(s: String): JsonNode = J.instance.textNode(s)
  private def num(n: Long): JsonNode = J.instance.numberNode(n)
  private def nullable[A](value: Option[A])(encode: A => JsonNode): JsonNode =
    value.fold[JsonNode](J.instance.nullNode())(encode)
  private def arr[A](values: Iterable[A])(encode: A => JsonNode): JsonNode =
    val node = J.instance.arrayNode()
    values.foreach(v => node.add(encode(v)))
    node
  private def low(value: scala.reflect.Enum): JsonNode = str(value.toString.toLowerCase(java.util.Locale.ROOT))
  private def cycle(c: Cycle): JsonNode = obj("start_day" -> num(c.start), "end_day" -> num(c.end))
  private def invoiceId(id: InvoiceId): JsonNode =
    obj("subscription_id" -> str(id.subscription), "cycle_start_day" -> num(id.start))
  private def subscription(s: Subscription): JsonNode =
    val (state, trial, active, ended, reason) = s.service match
      case Service.Trial(end) => ("trial", Some(end), None, None, None)
      case Service.Active(c, _, _, _) => ("active", None, Some(c), None, None)
      case Service.Ended(end, why) => ("ended", None, None, Some(end), Some(why))
    obj("subscription_id" -> str(s.id), "state" -> str(state), "plan" -> str(s.plan),
      "cancel_pending" -> J.instance.booleanNode(s.cancelPending),
      "trial_end_day" -> nullable(trial)(x => num(x)), "cycle" -> nullable(active)(cycle),
      "service_end_day_exclusive" -> nullable(ended)(x => num(x)), "end_reason" -> nullable(reason)(str))
  private def attempt(a: Attempt): JsonNode =
    obj("ordinal" -> num(a.ordinal), "day" -> num(a.day), "decision" -> low(a.decision),
      "next_due_day" -> nullable(a.nextDue)(x => num(x)))
  private def line(l: Line): JsonNode =
    obj("start_day" -> num(l.segment.start), "end_day" -> num(l.end), "plan" -> str(l.segment.plan),
      "version" -> str(l.segment.price.version), "unit_price" -> num(l.segment.price.units),
      "numerator" -> num(l.numerator))
  private def invoice(i: Invoice): JsonNode =
    obj("invoice_id" -> invoiceId(i.id), "issued_day" -> num(i.cycle.end), "cycle" -> cycle(i.cycle),
      "pricing_policy" -> str("invoice_half_up_30_v1"), "lines" -> arr(i.lines)(line),
      "amount" -> num(i.amount), "state" -> low(i.state),
      "next_due_day" -> nullable(i.nextDue)(x => num(x)), "attempts" -> arr(i.attempts)(attempt))
  private def result(r: Result): JsonNode = r match
    case Result.Day(day) => obj("day" -> num(day))
    case Result.SubscriptionView(s) => subscription(s)
    case Result.InvoiceView(i) => invoice(i)
    case Result.InvoiceList(xs) => arr(xs)(invoice)
  private def event(e: Event): JsonNode =
    def tagged(kind: String, day: Int, fields: (String, JsonNode)*) =
      obj((Vector("kind" -> str(kind), "day" -> num(day)) ++ fields)*)
    import Event.*
    e match
      case TrialStarted(day, id, plan, end) =>
        tagged("trial_started", day, "subscription_id" -> str(id), "plan" -> str(plan), "trial_end_day" -> num(end))
      case CycleOpened(day, id, plan, c, price) =>
        tagged("cycle_opened", day, "subscription_id" -> str(id), "plan" -> str(plan), "cycle" -> cycle(c),
          "version" -> str(price.version), "unit_price" -> num(price.units))
      case ServiceEnded(day, id, reason) =>
        tagged("service_ended", day, "subscription_id" -> str(id), "reason" -> str(reason))
      case InvoiceIssued(day, id, amount) =>
        tagged("invoice_issued", day, "invoice_id" -> invoiceId(id), "amount" -> num(amount))
      case CancellationScheduled(day, id, effective) =>
        tagged("cancellation_scheduled", day, "subscription_id" -> str(id), "effective_day" -> num(effective))
      case CancellationCleared(day, id) => tagged("cancellation_cleared", day, "subscription_id" -> str(id))
      case PlanSwitched(day, id, prior, plan, price) =>
        tagged("plan_switched", day, "subscription_id" -> str(id), "prior_plan" -> str(prior), "plan" -> str(plan),
          "version" -> str(price.version), "unit_price" -> num(price.units))
      case PlanSwitchScheduled(day, id, plan, effective) =>
        tagged("plan_switch_scheduled", day, "subscription_id" -> str(id), "plan" -> str(plan),
          "effective_day" -> num(effective))
      case CollectionAttempted(day, id, a, state) =>
        tagged("collection_attempted", day, "invoice_id" -> invoiceId(id), "attempt" -> attempt(a), "state" -> low(state))

  def write(request: Request, reply: Either[String, Reply]): JsonNode =
    val envelope = Vector("step" -> str(request.step), "op" -> str(request.tag))
    reply match
      case Left(error) => obj((envelope ++ Vector("error" -> str(error), "events" -> J.instance.arrayNode()))*)
      case Right(r) => obj((envelope ++ Vector("result" -> result(r.result), "events" -> arr(r.events)(event)))*)

object Main:
  def main(args: Array[String]): Unit =
    try
      require(args.length == 1, "usage: billing CONFIG.json < commands.jsonl")
      val config = Wire.readConfig(Wire.parse(Files.readString(Path.of(args.head))))
      val requests = scala.io.Source.stdin.getLines().map(x => Wire.readRequest(Wire.parse(x), config.revision)).toVector
      require(requests.map(_.step).distinct.size == requests.size, "duplicate step")
      val billing = new Billing(config)
      requests.foreach(r => println(Wire.mapper.writeValueAsString(Wire.write(r, billing(r)))))
    catch
      case NonFatal(e) =>
        System.err.println(s"invalid billing trace: ${e.getMessage}")
        sys.exit(2)
