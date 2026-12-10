#!/usr/bin/env python3
"""Independent, in-memory recurring-billing reference; no external effects."""
from copy import deepcopy
import json
import re
import sys

HORIZON = 10_000
ID = re.compile(r"[a-z0-9_-]{1,64}")
READS = {"read_subscription", "read_invoice", "list_invoices"}


class Invalid(ValueError):
    """Malformed trace; not part of the domain response protocol."""


def must(ok, message):
    if not ok:
        raise Invalid(message)


def fields(obj, *names):
    must(type(obj) is dict and obj.keys() == set(names),
         "expected fields: " + ", ".join(sorted(names)))


def ident(value):
    must(type(value) is str and ID.fullmatch(value) is not None, "invalid identifier")


def integer(value, low=0, high=HORIZON):
    must(type(value) is int and low <= value <= high, "integer out of bounds")


def choice(value, options):
    must(type(value) is str and value in options, "invalid tag")


def nonempty_array(value):
    must(type(value) is list and bool(value), "expected nonempty array")


def object_pairs(pairs):
    result = {}
    for key, value in pairs:
        must(key not in result, "duplicate object field: " + key)
        result[key] = value
    return result


def noninteger(token):
    raise Invalid("unsupported numeric token: " + token)


def parse(text):
    return json.loads(text, object_pairs_hook=object_pairs,
                      parse_float=noninteger, parse_constant=noninteger)


def validate_config(config):
    fields(config, "revision", "retry_policy", "catalog")
    revision = config["revision"]
    choice(revision, ("b0", "b1", "b2", "b3", "b4"))
    choice(config["retry_policy"], ("single",) if revision in ("b0", "b1")
           else ("retry2", "retry3"))
    catalog = config["catalog"]
    nonempty_array(catalog)
    prior_plan = ""
    for entry in catalog:
        fields(entry, "plan", "versions")
        plan, versions = entry["plan"], entry["versions"]
        ident(plan)
        must(prior_plan < plan, "catalog plan order")
        prior_plan = plan
        nonempty_array(versions)
        prior_day, seen = -1, set()
        for version in versions:
            fields(version, "version", "effective_day", "unit_price")
            key, day = version["version"], version["effective_day"]
            ident(key)
            integer(day)
            integer(version["unit_price"], 1, 1_000_000_000)
            must(key not in seen and day > prior_day, "catalog version uniqueness/order")
            seen.add(key)
            prior_day = day
        if revision not in ("b3", "b4"):
            must(len(versions) == 1 and prior_day == 0, "required one day-zero version")


ARGS = {
    "advance": ("day",),
    "start": ("subscription_id", "plan", "trial"),
    "cancel": ("subscription_id",),
    "reactivate": ("subscription_id",),
    "switch": ("subscription_id", "plan"),
    "schedule_switch": ("subscription_id", "plan"),
    "attempt": ("invoice_id", "decision"),
    "read_subscription": ("subscription_id",),
    "read_invoice": ("invoice_id",),
    "list_invoices": ("subscription_id",),
}


def validate_commands(commands, revision=None):
    seen = set()
    for c in commands:
        must(type(c) is dict, "command must be an object")
        op = c.get("op")
        choice(op, ARGS)
        must(op != "schedule_switch" or revision == "b4", "invalid tag")
        envelope = ("step", "op") if op in READS else ("step", "op", "client_id", "key")
        fields(c, *envelope, *ARGS[op])
        for k in ("step", "client_id", "key", "subscription_id", "plan"):
            if k in c:
                ident(c[k])
        must(c["step"] not in seen, "duplicate step")
        seen.add(c["step"])
        if "invoice_id" in c:
            invoice = c["invoice_id"]
            fields(invoice, "subscription_id", "cycle_start_day")
            ident(invoice["subscription_id"])
            integer(invoice["cycle_start_day"])
        if op == "advance":
            integer(c["day"])
        if op == "start":
            must(type(c["trial"]) is bool, "trial must be Boolean")
        if op == "attempt":
            choice(c["decision"], ("success", "failure"))


class Rejection(Exception):
    """Business rejection, cached like any other first receipt."""


def require(ok, code):
    if not ok:
        raise Rejection(code)


def interval(start, end):
    return {"start_day": start, "end_day": end}


def event(kind, day, **payload):
    return dict(kind=kind, day=day, **payload)


def retry2(ordinal, day):
    return day + 1 if ordinal == 1 else None


def retry3(ordinal, day):
    return day + ordinal if ordinal <= 2 else None


class Engine:
    """The public runner validates the whole trace before constructing this."""

    def __init__(self, config, after_failure=None):
        self.day = 0
        self.revision = config["revision"]
        self.catalog = {r["plan"]: deepcopy(r["versions"]) for r in config["catalog"]}
        self.after_failure = after_failure if after_failure is not None else {
            "single": None, "retry2": retry2, "retry3": retry3,
        }[config["retry_policy"]]
        self.subs = {}
        self.segments = {}
        self.switched = {}
        self.scheduled = {}
        self.invoices = {}
        self.receipts = {}

    def apply(self, c):
        op, step = c["op"], c["step"]
        envelope = dict(step=step, op=op)
        identity = None
        if op not in READS:
            identity = c["client_id"], c["key"]
            payload = {k: v for k, v in c.items() if k != "step"}
            if identity in self.receipts:
                old_payload, receipt = self.receipts[identity]
                if old_payload != payload:
                    return dict(**envelope, error="key_conflict", events=[])
                return dict(step=step, **deepcopy(receipt))
        try:
            result, events = getattr(self, op)(c)
            receipt = dict(op=op, result=result, events=events)
        except Rejection as error:
            receipt = dict(op=op, error=str(error), events=[])
        if identity is not None:
            self.receipts[identity] = deepcopy((payload, receipt))
        return dict(step=step, **deepcopy(receipt))

    def price(self, plan, day):
        require(plan in self.catalog, "unknown_plan")
        for version in reversed(self.catalog[plan]):
            if version["effective_day"] <= day:
                return {k: version[k] for k in ("version", "unit_price")}
        raise Rejection("plan_not_yet_available")

    @staticmethod
    def boundary(s):
        if s["state"] == "trial":
            return s["trial_end_day"]
        if s["state"] == "active":
            return s["cycle"]["end_day"]
        return None

    def open_cycle(self, subscription, day, price):
        key, plan = subscription["subscription_id"], subscription["plan"]
        cycle = interval(day, day + 30)
        subscription.update(state="active", trial_end_day=None, cycle=cycle)
        self.segments[key] = [dict(start_day=day, plan=plan, **price)]
        return event("cycle_opened", day, subscription_id=key, plan=plan, cycle=cycle, **price)

    def end_service(self, subscription, day, reason):
        key = subscription["subscription_id"]
        subscription.update(state="ended", cancel_pending=False, trial_end_day=None,
                            cycle=None, service_end_day_exclusive=day, end_reason=reason)
        return event("service_ended", day, subscription_id=key, reason=reason)

    def issue(self, subscription, day):
        key, cycle = subscription["subscription_id"], subscription["cycle"]
        start = cycle["start_day"]
        accrual = self.segments.pop(key)
        ends = [s["start_day"] for s in accrual[1:]] + [day]
        lines = [dict(**s, end_day=end,
                      numerator=s["unit_price"] * (end - s["start_day"]))
                 for s, end in zip(accrual, ends)]
        amount = (sum(line["numerator"] for line in lines) + 15) // 30
        invoice_id = dict(subscription_id=key, cycle_start_day=start)
        assert (key, start) not in self.invoices
        self.invoices[key, start] = dict(invoice_id=invoice_id, issued_day=day, cycle=cycle,
            pricing_policy="invoice_half_up_30_v1", lines=lines, amount=amount,
            state="collectible", next_due_day=day, attempts=[])
        return event("invoice_issued", day, invoice_id=invoice_id, amount=amount)

    def advance(self, c):
        day = c["day"]
        require(day >= self.day, "time_regression")
        events = []
        while True:
            pending = ((boundary, key) for key, s in self.subs.items()
                       if (boundary := self.boundary(s)) is not None and boundary <= day)
            due = min(pending, default=None)
            if due is None:
                break
            boundary, key = due
            s = self.subs[key]
            if s["state"] == "active":
                events.append(self.issue(s, boundary))
            scheduled_plan = self.scheduled.pop(key, None)
            if s["cancel_pending"]:
                events.append(self.end_service(s, boundary, "cancelled"))
            elif boundary + 30 > HORIZON:
                events.append(self.end_service(s, boundary, "horizon"))
            else:
                if scheduled_plan is not None:
                    s["plan"] = scheduled_plan
                events.append(self.open_cycle(s, boundary, self.price(s["plan"], boundary)))
        self.day = day
        return dict(day=day), events

    def start(self, c):
        key, plan, trial = c["subscription_id"], c["plan"], c["trial"]
        require(key not in self.subs, "duplicate_subscription")
        price = self.price(plan, self.day)
        require(self.day + (35 if trial else 30) <= HORIZON, "horizon_exceeded")
        s = dict(subscription_id=key, state="trial" if trial else "active",
                 plan=plan, cancel_pending=False, trial_end_day=None,
                 cycle=None, service_end_day_exclusive=None, end_reason=None)
        if trial:
            s["trial_end_day"] = self.day + 5
            e = event("trial_started", self.day, subscription_id=key, plan=plan,
                      trial_end_day=s["trial_end_day"])
        else:
            e = self.open_cycle(s, self.day, price)
        self.subs[key] = s
        return s, [e]

    def sub(self, c, missing="unknown_subscription"):
        key = c["subscription_id"]
        require(key in self.subs, missing)
        return self.subs[key]

    def cancel(self, c):
        s = self.sub(c)
        require(s["state"] != "ended", "invalid_subscription_state")
        require(not s["cancel_pending"], "already_pending")
        s["cancel_pending"] = True
        return s, [event("cancellation_scheduled", self.day, subscription_id=s["subscription_id"],
                         effective_day=self.boundary(s))]

    def reactivate(self, c):
        s = self.sub(c)
        require(s["state"] != "ended", "invalid_subscription_state")
        require(s["cancel_pending"], "nothing_pending")
        s["cancel_pending"] = False
        return s, [event("cancellation_cleared", self.day, subscription_id=s["subscription_id"])]

    def switch(self, c):
        s = self.sub(c)
        key, plan = s["subscription_id"], c["plan"]
        require(s["state"] == "active", "invalid_subscription_state")
        opening = self.day == s["cycle"]["start_day"]
        require(self.revision != "b0" or opening, "invalid_change_day")
        require(self.switched.get(key) != self.day, "already_switched_today")
        price = self.price(plan, self.day)
        prior = s["plan"]
        require(plan != prior, "same_plan")
        s["plan"] = plan
        segment = dict(start_day=self.day, plan=plan, **price)
        if opening:
            self.segments[key] = [segment]
        else:
            self.segments[key].append(segment)
        self.switched[key] = self.day
        return s, [event("plan_switched", self.day, subscription_id=key, prior_plan=prior,
                         plan=plan, **price)]

    def schedule_switch(self, c):
        s = self.sub(c)
        key, plan = s["subscription_id"], c["plan"]
        require(s["state"] == "active", "invalid_subscription_state")
        require(key not in self.scheduled, "already_scheduled")
        self.price(plan, self.day)  # Availability only; do not lock the price.
        require(plan != s["plan"], "same_plan")
        self.scheduled[key] = plan
        return s, [event("plan_switch_scheduled", self.day, subscription_id=key,
                         plan=plan, effective_day=self.boundary(s))]

    def invoice(self, c, missing):
        inv = c["invoice_id"]
        key = inv["subscription_id"], inv["cycle_start_day"]
        require(key in self.invoices, missing)
        return self.invoices[key]

    def attempt(self, c):
        inv = self.invoice(c, "unknown_invoice")
        require(inv["state"] == "collectible", "terminal_invoice")
        require(self.day >= inv["next_due_day"], "not_due")
        history = inv["attempts"]
        require(not history or history[-1]["day"] != self.day, "already_attempted_today")
        ordinal, decision = len(history) + 1, c["decision"]
        due = None
        if decision == "success":
            state = "paid"
        else:
            if self.after_failure is not None:
                proposed = self.after_failure(ordinal, self.day)
                if type(proposed) is int and self.day < proposed <= HORIZON:
                    due = proposed
            state = "exhausted" if due is None else "collectible"
        attempt = dict(ordinal=ordinal, day=self.day, decision=decision, next_due_day=due)
        inv.update(state=state, next_due_day=due)
        history.append(attempt)
        return inv, [event("collection_attempted", self.day, invoice_id=inv["invoice_id"],
                           attempt=attempt, state=state)]

    def read_subscription(self, c):
        return self.sub(c, "not_found"), []

    def read_invoice(self, c):
        return self.invoice(c, "not_found"), []

    def list_invoices(self, c):
        s = self.sub(c, "not_found")
        starts = sorted(start for key, start in self.invoices if key == s["subscription_id"])
        return [self.invoices[s["subscription_id"], start] for start in starts], []


def run(config, commands, *, after_failure=None):
    validate_config(config)
    commands = list(commands)
    validate_commands(commands, config["revision"])
    engine = Engine(config, after_failure)
    for command in commands:
        yield engine.apply(command)


def main(argv):
    if len(argv) != 2:
        print("usage: oracle.py CONFIG.json < commands.jsonl", file=sys.stderr)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as file:
            config = parse(file.read())
        commands = [parse(line.decode("utf-8")) for line in sys.stdin.buffer]
        for receipt in run(config, commands):
            print(json.dumps(receipt, ensure_ascii=True, separators=(",", ":"), sort_keys=True))
    except (OSError, ValueError) as error:
        print("invalid billing trace:", error, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
