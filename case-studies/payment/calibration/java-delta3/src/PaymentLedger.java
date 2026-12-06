import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/** Serial, in-memory G03 ledger. No transport or fixture dependencies. */
final class PaymentLedger {
    sealed interface Command permits Write, ReadSummary, ReadTimeline, ReadSummaries {}
    sealed interface Write extends Command permits Authorize, Capture, Expire, Refund {
        String payment();
        String key();
        long at();
    }
    record Authorize(String payment, String key, long at, long amount, boolean approved) implements Write {}
    record Capture(String payment, String key, long at, long amount) implements Write {}
    record Refund(String payment, String key, long at, long amount) implements Write {}
    record Expire(String payment, String key, long at) implements Write {}
    record ReadSummary(String payment) implements Command {}
    record ReadTimeline(String payment) implements Command {}
    record ReadSummaries() implements Command {}

    enum Error {
        unknown_payment, already_exists, invalid_state, invalid_amount,
        exceeds_remaining, policy_denied, key_conflict
    }
    enum Status { authorized, declined, expired, partially_captured, captured, partially_refunded, refunded }

    sealed interface Outcome permits Failed, Changed, Captured, Refunded, Summary, Timeline, Summaries {}
    sealed interface Transition permits Failed, Applied {}
    record Failed(Error error) implements Outcome, Transition {}
    record Changed(String payment, Status result) implements Outcome {}
    record Captured(String payment, Status result, long amount) implements Outcome {}
    record Refunded(String payment, Status result, long amount) implements Outcome {}
    record Summary(Snapshot summary) implements Outcome {}
    record Timeline(List<Event> timeline) implements Outcome {}
    record Summaries(List<Snapshot> summaries) implements Outcome {}

    record Event(String key, Status kind, long at, long amount) {}
    record Snapshot(String payment, Status state, long authorized, long captured, long refunded) {}

    private record Payment(Status status, long authorized, long captured, long refunded) {
        Snapshot snapshot(String id) { return new Snapshot(id, status, authorized, captured, refunded); }

        Payment addCapture(long amount) {
            var total = captured + amount;
            var next = total == authorized ? Status.captured : Status.partially_captured;
            return new Payment(next, authorized, total, refunded);
        }

        Payment addRefund(long amount) {
            var total = refunded + amount;
            var next = total == captured ? Status.refunded : Status.partially_refunded;
            return new Payment(next, authorized, captured, total);
        }
    }
    private record Applied(Payment next, Event event, Outcome outcome) implements Transition {}
    private record IdempotencyKey(String payment, String key) {}
    private record Replay(Write request, Outcome outcome) {}

    private final Map<String, Payment> payments = new LinkedHashMap<>();
    private final Map<String, List<Event>> events = new HashMap<>();
    private final Map<IdempotencyKey, Replay> replays = new HashMap<>();

    private final RefundPolicy refundPolicy;

    PaymentLedger(RefundPolicy refundPolicy) {
        this.refundPolicy = Objects.requireNonNull(refundPolicy);
    }

    Outcome submit(Command command) {
        return switch (command) {
            case Write write -> write(write);
            case ReadSummary read -> {
                var state = payments.get(read.payment());
                yield state == null ? new Failed(Error.unknown_payment) : new Summary(state.snapshot(read.payment()));
            }
            case ReadTimeline read -> {
                var history = events.get(read.payment());
                yield history == null ? new Failed(Error.unknown_payment)
                    : new Timeline(history.stream()
                        .sorted(Comparator.comparingLong(Event::at).thenComparing(Event::key))
                        .toList());
            }
            case ReadSummaries ignored -> new Summaries(payments.entrySet().stream()
                .map(entry -> entry.getValue().snapshot(entry.getKey())).toList());
        };
    }

    private Outcome write(Write request) {
        var id = new IdempotencyKey(request.payment(), request.key());
        var previous = replays.get(id);
        if (previous != null) {
            return previous.request().equals(request) ? previous.outcome() : new Failed(Error.key_conflict);
        }

        var payment = payments.get(request.payment());
        Outcome outcome = switch (transition(request, payment)) {
            case Failed failure -> failure;
            case Applied applied -> {
                payments.put(request.payment(), applied.next());
                events.computeIfAbsent(request.payment(), ignored -> new ArrayList<>()).add(applied.event());
                yield applied.outcome();
            }
        };
        replays.put(id, new Replay(request, outcome));
        return outcome;
    }

    private Transition transition(Write request, Payment payment) {
        return switch (request) {
            case Authorize auth -> authorize(auth, payment);
            case Capture capture -> capture(capture, payment);
            case Expire expire -> expire(expire, payment);
            case Refund refund -> refund(refund, payment);
        };
    }

    private static Transition authorize(Authorize request, Payment payment) {
        if (payment != null) return new Failed(Error.already_exists);
        if (request.amount() <= 0) return new Failed(Error.invalid_amount);
        var status = request.approved() ? Status.authorized : Status.declined;
        var next = new Payment(status, request.approved() ? request.amount() : 0, 0, 0);
        return new Applied(next, new Event(request.key(), status, request.at(), request.amount()),
            new Changed(request.payment(), status));
    }

    private static Transition capture(Capture request, Payment payment) {
        if (payment == null) return new Failed(Error.unknown_payment);
        if (payment.status() != Status.authorized && payment.status() != Status.partially_captured)
            return new Failed(Error.invalid_state);
        if (request.amount() <= 0) return new Failed(Error.invalid_amount);
        if (request.amount() > payment.authorized() - payment.captured())
            return new Failed(Error.exceeds_remaining);
        var next = payment.addCapture(request.amount());
        return new Applied(next, new Event(request.key(), Status.captured, request.at(), request.amount()),
            new Captured(request.payment(), Status.captured, request.amount()));
    }

    private Transition refund(Refund request, Payment payment) {
        if (payment == null) return new Failed(Error.unknown_payment);
        if (payment.status() != Status.captured && payment.status() != Status.partially_refunded)
            return new Failed(Error.invalid_state);
        if (request.amount() <= 0) return new Failed(Error.invalid_amount);
        if (request.amount() > payment.captured() - payment.refunded())
            return new Failed(Error.exceeds_remaining);
        if (!refundPolicy.allows(request.amount())) return new Failed(Error.policy_denied);
        var next = payment.addRefund(request.amount());
        return new Applied(next, new Event(request.key(), Status.refunded, request.at(), request.amount()),
            new Refunded(request.payment(), Status.refunded, request.amount()));
    }

    private static Transition expire(Expire request, Payment payment) {
        if (payment == null) return new Failed(Error.unknown_payment);
        if (payment.status() != Status.authorized) return new Failed(Error.invalid_state);
        var next = new Payment(Status.expired, payment.authorized(), 0, 0);
        return new Applied(next, new Event(request.key(), Status.expired, request.at(), 0),
            new Changed(request.payment(), Status.expired));
    }
}
