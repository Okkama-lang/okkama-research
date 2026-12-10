import com.fasterxml.jackson.core.JsonParser;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

public final class Billing {
    private static final int CYCLE = 30, TRIAL = 5, HORIZON = 10_000;
    private static final String PRICE_POLICY = "invoice_half_up_30_v1";

    record Price(String version, long units) {}
    record PlanPrices(NavigableMap<Integer, Price> history) {
        PlanPrices { history = Collections.unmodifiableNavigableMap(new TreeMap<>(history)); }
        Optional<Price> effectiveAt(int day) {
            var entry = history.floorEntry(day);
            return entry == null ? Optional.empty() : Optional.of(entry.getValue());
        }
    }
    enum Revision { b0, b1, b2, b3, b4 }

    sealed interface FailureDecision permits Exhausted, NextDue {}
    record Exhausted() implements FailureDecision {}
    record NextDue(int day) implements FailureDecision {}
    @FunctionalInterface
    interface RetryPolicy {
        FailureDecision afterFailure(int ordinal, int actualDay);
    }
    enum RetryPreset {
        single, retry2, retry3;
        RetryPolicy policy() {
            return switch (this) {
                case single -> (ordinal, day) -> new Exhausted();
                case retry2 -> (ordinal, day) -> ordinal == 1 ? new NextDue(day + 1) : new Exhausted();
                case retry3 -> (ordinal, day) -> switch (ordinal) {
                    case 1 -> new NextDue(day + 1);
                    case 2 -> new NextDue(day + 2);
                    default -> new Exhausted();
                };
            };
        }
    }
    record Config(Revision revision, RetryPreset preset, Map<String, PlanPrices> catalog) {
        Config { catalog = Map.copyOf(catalog); }
    }
    record Cycle(int start_day, int end_day) {}
    record Segment(int day, String plan, Price price) {}

    /** An open period holds price snapshots; closing it converts them into immutable invoice lines. */
    record Period(Cycle cycle, List<Segment> segments, OptionalInt lastSwitchDay) {
        Period { segments = List.copyOf(segments); }
        static Period open(Cycle cycle, String plan, Price price) {
            return new Period(cycle, List.of(new Segment(cycle.start_day, plan, price)), OptionalInt.empty());
        }
        Period change(int day, String plan, Price price) {
            var next = new ArrayList<Segment>();
            if (day > cycle.start_day) next.addAll(segments);
            next.add(new Segment(day, plan, price));
            return new Period(cycle, next, OptionalInt.of(day));
        }
        boolean switchedOn(int day) {
            return lastSwitchDay.isPresent() && lastSwitchDay.getAsInt() == day;
        }
        List<Line> lines() {
            var lines = new ArrayList<Line>(segments.size());
            for (int i = 0; i < segments.size(); i++) {
                var segment = segments.get(i);
                int end = i + 1 == segments.size() ? cycle.end_day : segments.get(i + 1).day;
                lines.add(new Line(segment.day, end, segment.plan, segment.price.version, segment.price.units,
                                   segment.price.units * (end - segment.day)));
            }
            return List.copyOf(lines);
        }
    }
    record InvoiceId(String subscription_id, int cycle_start_day) {}
    enum EndReason { cancelled, horizon }
    enum Decision { success, failure }
    enum InvoiceState { collectible, paid, exhausted }

    sealed interface Service permits Trial, Active, Ended {}
    record Trial(int until, boolean pending) implements Service {}
    record Active(Period period, boolean pending, Optional<String> nextPlan) implements Service {}
    record Ended(int day, EndReason reason) implements Service {}
    record Subscription(String id, String plan, Service service) {
        SubscriptionView view() {
            return switch (service) {
                case Trial(int until, boolean pending) ->
                    new SubscriptionView(id, "trial", plan, pending, until, null, null, null);
                case Active a ->
                    new SubscriptionView(id, "active", plan, a.pending, null, a.period.cycle, null, null);
                case Ended(int day, EndReason reason) ->
                    new SubscriptionView(id, "ended", plan, false, null, null, day, reason);
            };
        }
        OptionalInt boundary() {
            return switch (service) {
                case Trial t -> OptionalInt.of(t.until);
                case Active a -> OptionalInt.of(a.period.cycle.end_day);
                case Ended ignored -> OptionalInt.empty();
            };
        }
    }
    record SubscriptionView(String subscription_id, String state, String plan, boolean cancel_pending,
                            Integer trial_end_day, Cycle cycle, Integer service_end_day_exclusive,
                            EndReason end_reason) {}
    record Line(int start_day, int end_day, String plan, String version, long unit_price, long numerator) {}
    record AttemptView(int ordinal, int day, Decision decision, Integer next_due_day) {}
    record InvoiceTerms(InvoiceId id, Cycle cycle, List<Line> lines, long amount) {
        InvoiceTerms { lines = List.copyOf(lines); }
    }
    sealed interface Collection permits Collectible, Terminal {}
    record Collectible(int due) implements Collection {}
    record Terminal(InvoiceState state) implements Collection {}
    record Invoice(InvoiceTerms terms, Collection collection, List<AttemptView> attempts) {
        Invoice { attempts = List.copyOf(attempts); }

        Invoice after(AttemptView attempt) {
            Collection next = switch (attempt.decision) {
                case success -> new Terminal(InvoiceState.paid);
                case failure -> attempt.next_due_day == null
                    ? new Terminal(InvoiceState.exhausted)
                    : new Collectible(attempt.next_due_day);
            };
            var history = new ArrayList<>(attempts);
            history.add(attempt);
            return new Invoice(terms, next, history);
        }

        InvoiceView view() {
            return switch (collection) {
                case Collectible(int due) -> projection(InvoiceState.collectible, due);
                case Terminal(var state) -> projection(state, null);
            };
        }
        InvoiceView projection(InvoiceState state, Integer due) {
            return new InvoiceView(terms.id, terms.cycle.end_day, terms.cycle, PRICE_POLICY,
                                   terms.lines, terms.amount, state, due, attempts);
        }
    }
    record InvoiceView(InvoiceId invoice_id, int issued_day, Cycle cycle, String pricing_policy,
                       List<Line> lines, long amount, InvoiceState state, Integer next_due_day,
                       List<AttemptView> attempts) {}

    sealed interface Operation permits Write, Read {}
    sealed interface Write extends Operation permits Advance, Start, Cancel, Reactivate, Switch, ScheduleSwitch, Attempt {}
    sealed interface Read extends Operation permits ReadSubscription, ReadInvoice, ListInvoices {}
    record Advance(int day) implements Write {}
    record Start(String id, String plan, boolean trial) implements Write {}
    record Cancel(String id) implements Write {}
    record Reactivate(String id) implements Write {}
    record Switch(String id, String plan) implements Write {}
    record ScheduleSwitch(String id, String plan) implements Write {}
    record Attempt(InvoiceId id, Decision decision) implements Write {}
    record ReadSubscription(String id) implements Read {}
    record ReadInvoice(InvoiceId id) implements Read {}
    record ListInvoices(String id) implements Read {}
    record Identity(String client, String key) {}
    sealed interface Input permits Request, Query { String step(); String op(); }
    record Request(String step, String op, Identity identity, Write payload) implements Input {}
    record Query(String step, String op, Read payload) implements Input {}

    sealed interface Receipt permits Accepted, Rejected {}
    record Accepted(Object result, List<Map<String, Object>> events) implements Receipt {
        Accepted { events = List.copyOf(events); }
    }
    record Rejected(String error) implements Receipt {}
    record Entry(Write payload, Receipt receipt) {}

    static final class Engine {
        private record Boundary(int day, String id) {}
        private final Revision revision;
        private final Map<String, PlanPrices> catalog;
        private final RetryPolicy retryPolicy;
        private final Map<String, Subscription> subscriptions = new HashMap<>();
        private final Map<String, NavigableMap<Integer, Invoice>> invoices = new HashMap<>();
        private final Map<Identity, Entry> replay = new HashMap<>();
        private final PriorityQueue<Boundary> due = new PriorityQueue<>(
            Comparator.comparingInt(Boundary::day).thenComparing(Boundary::id));
        private int day;

        Engine(Config config, RetryPolicy retryPolicy) {
            this.revision = config.revision;
            this.catalog = config.catalog;
            this.retryPolicy = Objects.requireNonNull(retryPolicy);
        }

        Map<String, Object> accept(Input input) {
            Receipt receipt = switch (input) {
                case Query q -> read(q.payload);
                case Request r -> request(r);
            };
            return switch (receipt) {
                case Accepted(var result, var events) ->
                    Map.of("step", input.step(), "op", input.op(), "result", result, "events", events);
                case Rejected(var error) ->
                    Map.of("step", input.step(), "op", input.op(), "error", error, "events", List.of());
            };
        }

        private Receipt request(Request request) {
            var entry = replay.get(request.identity);
            if (entry != null)
                return entry.payload.equals(request.payload) ? entry.receipt : reject("key_conflict");
            var receipt = switch (request.payload) {
                case Advance a -> advance(a.day);
                case Start s -> start(s);
                case Cancel c -> changeCancellation(c.id, true);
                case Reactivate r -> changeCancellation(r.id, false);
                case Switch s -> switchPlan(s);
                case ScheduleSwitch s -> scheduleSwitch(s);
                case Attempt a -> attempt(a);
            };
            replay.put(request.identity, new Entry(request.payload, receipt));
            return receipt;
        }

        private Receipt read(Read query) {
            return switch (query) {
                case ReadSubscription(var id) -> {
                    var subscription = subscriptions.get(id);
                    yield subscription == null ? reject("not_found") : accept(subscription.view());
                }
                case ReadInvoice(var id) -> {
                    var invoice = invoice(id);
                    yield invoice == null ? reject("not_found") : accept(invoice.view());
                }
                case ListInvoices(var id) ->
                    !subscriptions.containsKey(id) ? reject("not_found") :
                    accept(invoices.get(id).values().stream().map(Invoice::view).toList());
            };
        }

        private Invoice invoice(InvoiceId id) {
            var forSubscription = invoices.get(id.subscription_id);
            return forSubscription == null ? null : forSubscription.get(id.cycle_start_day);
        }

        private Receipt advance(int target) {
            if (target < day) return reject("time_regression");
            var events = new ArrayList<Map<String, Object>>();
            while (!due.isEmpty() && due.element().day <= target) {
                var boundary = due.remove();
                var current = subscriptions.get(boundary.id);
                day = boundary.day;
                switch (current.service) {
                    case Trial t -> events.add(t.pending ? end(current, EndReason.cancelled) :
                                                           open(current.id, current.plan));
                    case Active a -> {
                        events.add(issue(current, a));
                        if (a.pending) events.add(end(current, EndReason.cancelled));
                        else if (day + CYCLE > HORIZON) events.add(end(current, EndReason.horizon));
                        else events.add(open(current.id, a.nextPlan.orElse(current.plan)));
                    }
                    case Ended ignored -> throw new IllegalStateException("Scheduled ended subscription");
                }
            }
            day = target;
            return new Accepted(Map.of("day", day), events);
        }

        private Receipt start(Start request) {
            var id = request.id;
            var plan = request.plan;
            if (subscriptions.containsKey(id)) return reject("duplicate_subscription");
            var planPrices = catalog.get(plan);
            if (planPrices == null) return reject("unknown_plan");
            var price = planPrices.effectiveAt(day);
            if (price.isEmpty()) return reject("plan_not_yet_available");
            if (day + CYCLE + (request.trial ? TRIAL : 0) > HORIZON) return reject("horizon_exceeded");
            invoices.put(id, new TreeMap<>());
            Map<String, Object> event;
            if (request.trial) {
                int until = day + TRIAL;
                schedule(new Subscription(id, plan, new Trial(until, false)));
                event = event("trial_started", "subscription_id", id, "plan", plan, "trial_end_day", until);
            } else {
                event = open(id, plan, price.orElseThrow());
            }
            return accept(subscriptions.get(id).view(), event);
        }

        private void schedule(Subscription subscription) {
            subscriptions.put(subscription.id, subscription);
            due.add(new Boundary(subscription.boundary().orElseThrow(), subscription.id));
        }

        private Map<String, Object> open(String id, String plan) {
            // Conversion and renewal run at their actual boundary day. An available plan never disappears.
            return open(id, plan, catalog.get(plan).effectiveAt(day).orElseThrow());
        }

        private Map<String, Object> open(String id, String plan, Price price) {
            var cycle = new Cycle(day, day + CYCLE);
            schedule(new Subscription(id, plan, new Active(Period.open(cycle, plan, price), false, Optional.empty())));
            return event("cycle_opened", "subscription_id", id, "plan", plan, "version", price.version,
                         "unit_price", price.units, "cycle", cycle);
        }

        private Map<String, Object> end(Subscription current, EndReason reason) {
            subscriptions.put(current.id, new Subscription(current.id, current.plan, new Ended(day, reason)));
            return event("service_ended", "subscription_id", current.id, "reason", reason);
        }

        private Map<String, Object> issue(Subscription current, Active active) {
            var cycle = active.period.cycle;
            var lines = active.period.lines();
            var numerator = lines.stream().mapToLong(Line::numerator).sum();
            var id = new InvoiceId(current.id, cycle.start_day);
            var terms = new InvoiceTerms(id, cycle, lines, (numerator + CYCLE / 2) / CYCLE);
            if (invoices.get(current.id).putIfAbsent(cycle.start_day, new Invoice(terms, new Collectible(day), List.of())) != null)
                throw new IllegalStateException("Duplicate cycle");
            return event("invoice_issued", "invoice_id", id, "amount", terms.amount);
        }

        private Receipt changeCancellation(String id, boolean pending) {
            var current = subscriptions.get(id);
            if (current == null) return reject("unknown_subscription");
            if (current.service instanceof Ended) return reject("invalid_subscription_state");
            if (current.view().cancel_pending == pending) return reject(pending ? "already_pending" : "nothing_pending");
            var service = switch (current.service) {
                case Trial t -> new Trial(t.until, pending);
                case Active a -> new Active(a.period, pending, a.nextPlan);
                case Ended ignored -> throw new IllegalStateException();
            };
            var updated = new Subscription(id, current.plan, service);
            subscriptions.put(id, updated);
            var event = pending
                ? event("cancellation_scheduled", "subscription_id", id, "effective_day", updated.boundary().orElseThrow())
                : event("cancellation_cleared", "subscription_id", id);
            return accept(updated.view(), event);
        }

        private Receipt switchPlan(Switch request) {
            var current = subscriptions.get(request.id);
            if (current == null) return reject("unknown_subscription");
            if (!(current.service instanceof Active active)) return reject("invalid_subscription_state");
            var period = active.period;
            if (revision == Revision.b0 && period.cycle.start_day != day) return reject("invalid_change_day");
            if (period.switchedOn(day)) return reject("already_switched_today");
            var planPrices = catalog.get(request.plan);
            if (planPrices == null) return reject("unknown_plan");
            var available = planPrices.effectiveAt(day);
            if (available.isEmpty()) return reject("plan_not_yet_available");
            if (current.plan.equals(request.plan)) return reject("same_plan");
            var price = available.orElseThrow();
            var updated = new Subscription(request.id, request.plan, new Active(period.change(day, request.plan, price), active.pending, active.nextPlan));
            subscriptions.put(request.id, updated);
            return accept(updated.view(), event("plan_switched", "subscription_id", request.id,
                "prior_plan", current.plan, "plan", request.plan, "version", price.version, "unit_price", price.units));
        }

        private Receipt scheduleSwitch(ScheduleSwitch request) {
            var current = subscriptions.get(request.id);
            if (current == null) return reject("unknown_subscription");
            if (!(current.service instanceof Active active)) return reject("invalid_subscription_state");
            if (active.nextPlan.isPresent()) return reject("already_scheduled");
            var prices = catalog.get(request.plan);
            if (prices == null) return reject("unknown_plan");
            if (prices.effectiveAt(day).isEmpty()) return reject("plan_not_yet_available");
            if (current.plan.equals(request.plan)) return reject("same_plan");
            var updated = new Subscription(current.id, current.plan,
                new Active(active.period, active.pending, Optional.of(request.plan)));
            subscriptions.put(current.id, updated);
            return accept(updated.view(), event("plan_switch_scheduled", "subscription_id", current.id,
                "plan", request.plan, "effective_day", active.period.cycle.end_day));
        }

        private Receipt attempt(Attempt request) {
            var current = invoice(request.id);
            if (current == null) return reject("unknown_invoice");
            if (!(current.collection instanceof Collectible collectible)) return reject("terminal_invoice");
            if (day < collectible.due) return reject("not_due");
            var history = current.attempts;
            if (!history.isEmpty() && history.getLast().day == day) return reject("already_attempted_today");

            int ordinal = history.size() + 1;
            Integer nextDue = null;
            if (request.decision == Decision.failure) {
                var decision = retryPolicy.afterFailure(ordinal, day);
                if (decision instanceof NextDue(var proposed) && proposed > day && proposed <= HORIZON)
                    nextDue = proposed;
            }
            var attempt = new AttemptView(ordinal, day, request.decision, nextDue);
            var updated = current.after(attempt);
            invoices.get(request.id.subscription_id).put(request.id.cycle_start_day, updated);
            var view = updated.view();
            return accept(view, event("collection_attempted", "invoice_id", request.id,
                                      "attempt", attempt, "state", view.state));
        }

        private Map<String, Object> event(String kind, Object... fields) {
            var values = new HashMap<String, Object>();
            values.put("kind", kind);
            values.put("day", day);
            for (int i = 0; i < fields.length; i += 2)
                values.put((String) fields[i], fields[i + 1]);
            return Map.copyOf(values);
        }
        private static Receipt accept(Object result) { return new Accepted(result, List.of()); }
        private static Receipt accept(Object result, Map<String, Object> event) {
            return new Accepted(result, List.of(event));
        }
        private static Receipt reject(String reason) { return new Rejected(reason); }
    }

    static final class Wire {
        private static final ObjectMapper JSON = new ObjectMapper()
            .enable(JsonParser.Feature.STRICT_DUPLICATE_DETECTION)
            .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS)
            .enable(com.fasterxml.jackson.databind.SerializationFeature.ORDER_MAP_ENTRIES_BY_KEYS);

        private static IllegalArgumentException bad(String detail) {
            return new IllegalArgumentException(detail);
        }
        private static void shape(JsonNode value, String fields) {
            var names = Set.of(fields.split(" "));
            if (value == null || !value.isObject() || value.size() != names.size())
                throw bad("expected exactly: " + fields);
            for (var name : names)
                if (!value.has(name)) throw bad("missing " + name);
        }
        private static String text(JsonNode value, String name) {
            var node = value.get(name);
            if (node == null || !node.isTextual()) throw bad("expected string: " + name);
            return node.textValue();
        }
        private static String identifier(JsonNode value, String name) {
            var id = text(value, name);
            if (!id.matches("[a-z0-9_-]{1,64}")) throw bad("invalid identifier: " + name);
            return id;
        }
        private static int bounded(JsonNode value, String name, int min, int max) {
            var node = value.get(name);
            if (node == null || !node.isIntegralNumber() || !node.canConvertToInt())
                throw bad("expected integer: " + name);
            var n = node.intValue();
            if (n < min || n > max) throw bad("outside supported range: " + name);
            return n;
        }
        private static int day(JsonNode value, String name) { return bounded(value, name, 0, HORIZON); }
        private static boolean bool(JsonNode value, String name) {
            var node = value.get(name);
            if (!node.isBoolean()) throw bad("expected boolean: " + name);
            return node.booleanValue();
        }
        private static InvoiceId invoiceId(JsonNode cmd) {
            var value = cmd.get("invoice_id");
            shape(value, "subscription_id cycle_start_day");
            return new InvoiceId(identifier(value, "subscription_id"), day(value, "cycle_start_day"));
        }
        private static final Set<String> READS = Set.of("read_subscription", "read_invoice", "list_invoices");

        static Input input(String line) throws IOException {
            var value = JSON.readTree(line);
            if (value == null || !value.isObject()) throw bad("expected command object");
            var op = text(value, "op");
            var step = identifier(value, "step");
            var extra = switch (op) {
                case "advance" -> "day";
                case "start" -> "subscription_id plan trial";
                case "cancel", "reactivate", "read_subscription", "list_invoices" -> "subscription_id";
                case "switch", "schedule_switch" -> "subscription_id plan";
                case "attempt" -> "invoice_id decision";
                case "read_invoice" -> "invoice_id";
                default -> throw bad("unknown operation");
            };
            shape(value, "step op " + (READS.contains(op) ? "" : "client_id key ") + extra);

            Operation payload = switch (op) {
                case "advance" -> new Advance(day(value, "day"));
                case "start" -> new Start(identifier(value, "subscription_id"), identifier(value, "plan"),
                                          bool(value, "trial"));
                case "cancel" -> new Cancel(identifier(value, "subscription_id"));
                case "reactivate" -> new Reactivate(identifier(value, "subscription_id"));
                case "switch" -> new Switch(identifier(value, "subscription_id"), identifier(value, "plan"));
                case "schedule_switch" -> new ScheduleSwitch(identifier(value, "subscription_id"), identifier(value, "plan"));
                case "attempt" -> new Attempt(invoiceId(value), Decision.valueOf(text(value, "decision")));
                case "read_subscription" -> new ReadSubscription(identifier(value, "subscription_id"));
                case "read_invoice" -> new ReadInvoice(invoiceId(value));
                case "list_invoices" -> new ListInvoices(identifier(value, "subscription_id"));
                default -> throw new AssertionError(op);
            };
            return switch (payload) {
                case Read read -> new Query(step, op, read);
                case Write write ->
                    new Request(step, op, new Identity(identifier(value, "client_id"), identifier(value, "key")), write);
            };
        }

        static Config config(Path configPath) throws IOException {
            var value = JSON.readTree(Files.readString(configPath, StandardCharsets.UTF_8));
            shape(value, "revision retry_policy catalog");
            var revision = Revision.valueOf(text(value, "revision"));
            var preset = RetryPreset.valueOf(text(value, "retry_policy"));
            var allowsRetry = revision.ordinal() >= Revision.b2.ordinal();
            if (allowsRetry == (preset == RetryPreset.single))
                throw bad("B0/B1 require single; B2/B3 require retry2 or retry3");
            var entries = value.get("catalog");
            if (!entries.isArray() || entries.isEmpty()) throw bad("catalog must be a nonempty array");
            var catalog = new HashMap<String, PlanPrices>();
            String previous = "";
            for (var entry : entries) {
                shape(entry, "plan versions");
                var plan = identifier(entry, "plan");
                if (previous.compareTo(plan) >= 0) throw bad("catalog plans must be strictly sorted");
                previous = plan;
                var versions = entry.get("versions");
                if (!versions.isArray() || versions.isEmpty()) throw bad("versions must be a nonempty array");
                if (revision.ordinal() < Revision.b3.ordinal() && versions.size() != 1) throw bad("B0–B2 require one version per plan");
                var history = new TreeMap<Integer, Price>();
                var ids = new HashSet<String>();
                int previousDay = -1;
                for (var version : versions) {
                    shape(version, "version effective_day unit_price");
                    var effective = day(version, "effective_day");
                    if (effective <= previousDay) throw bad("effective days must be strictly increasing");
                    if (revision.ordinal() < Revision.b3.ordinal() && effective != 0) throw bad("B0–B2 version must start on day zero");
                    previousDay = effective;
                    var id = identifier(version, "version");
                    if (!ids.add(id)) throw bad("version IDs must be unique within a plan");
                    history.put(effective, new Price(id, bounded(version, "unit_price", 1, 1_000_000_000)));
                }
                catalog.put(plan, new PlanPrices(history));
            }
            return new Config(revision, preset, catalog);
        }
    }

    public static void main(String[] args) throws IOException {
        if (args.length != 1) {
            System.err.println("usage: run CONFIG.json < commands.jsonl");
            System.exit(2);
        }
        var commands = new ArrayList<Input>();
        Config config;
        try (var in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8.newDecoder()))) {
            config = Wire.config(Path.of(args[0]));
            var steps = new HashSet<String>();
            String line;
            while ((line = in.readLine()) != null) {
                var command = Wire.input(line);
                if (config.revision != Revision.b4 && command instanceof Request r && r.payload instanceof ScheduleSwitch)
                    throw new IllegalArgumentException("schedule_switch requires b4");
                if (!steps.add(command.step())) throw new IllegalArgumentException("duplicate step");
                commands.add(command);
            }
        } catch (IllegalArgumentException | IOException error) {
            System.err.println("ingress: " + error.getMessage());
            System.exit(2);
            return;
        }
        var engine = new Engine(config, config.preset.policy());
        var out = new BufferedWriter(new OutputStreamWriter(System.out, StandardCharsets.UTF_8));
        for (var command : commands) {
            out.write(Wire.JSON.writeValueAsString(engine.accept(command)));
            out.write('\n');
        }
        out.flush();
    }
}
