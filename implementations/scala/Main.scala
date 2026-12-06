//> using scala 3.3.7
//> using dep com.lihaoyi::ujson:4.3.2
package research.payment

import scala.io.Source
import scala.util.Using
import ujson.{Arr, Obj, Value}

object Main:
  // ujson's implicit Long conversion emits a string, so encode explicitly.
  // All G01 protocol integers are within the exactly representable range.
  private def number(value: Long): Value = ujson.Num(value.toDouble)

  private def render(summary: Summary): Value =
    Obj("payment" -> summary.payment, "state" -> summary.state, "authorized" -> number(summary.authorized),
      "captured" -> number(summary.captured), "refunded" -> number(summary.refunded))

  private def render(event: Event): Value =
    Obj("key" -> event.key, "kind" -> event.kind, "at" -> number(event.at), "amount" -> number(event.amount))

  private def render(receipt: Receipt): Obj =
    val body = Obj("payment" -> receipt.payment, "result" -> receipt.kind)
    receipt.amount.foreach(amount => body("amount") = number(amount))
    body

  private def answer[A](result: Either[Failure, A])(encode: A => Obj): Obj =
    result.fold(failure => Obj("error" -> failure.code), encode)

  private def handle(ledger: Ledger, input: Value): (Ledger, Obj) =
    def payment = input("payment").str
    def amount = input("amount").num.toLong
    def write(mutation: Mutation): (Ledger, Obj) =
      val (next, outcome) = ledger.write(Write(payment, input("key").str, input("at").num.toLong, mutation))
      (next, answer(outcome)(render))
    input("op").str match
      case "authorize" => write(Mutation.Authorize(amount, input("approved").bool))
      case "capture" => write(Mutation.Capture(amount))
      case "expire" => write(Mutation.Expire)
      case "summary" => (ledger, answer(ledger.summary(payment))(summary => Obj("summary" -> render(summary))))
      case "timeline" => (ledger, answer(ledger.timeline(payment))(events => Obj("timeline" -> Arr.from(events.map(render)))))
      case "summaries" => (ledger, Obj("summaries" -> Arr.from(ledger.summaries.map(render))))
      case other => throw IllegalArgumentException(s"unsupported baseline command: ${other}")

  def main(args: Array[String]): Unit =
    require(args.length == 1, "expected prevalidated input JSONL file")
    Using.resource(Source.fromFile(args(0), "UTF-8")): source =>
      source.getLines().foldLeft(Ledger.empty): (ledger, line) =>
        val input = ujson.read(line)
        val (next, body) = handle(ledger, input)
        body("step") = input("step")
        println(ujson.write(body))
        next
