import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** Test-only typed caller; all engine paths use the same production entry points. */
public final class PolicySpy {
    record Call(int ordinal, int day) {}
    static final class Spy implements Billing.RetryPolicy {
        private final Billing.RetryPolicy delegate;
        final List<Call> calls = new ArrayList<>();
        Spy(Billing.RetryPolicy delegate) { this.delegate = delegate; }
        @Override public Billing.FailureDecision afterFailure(int ordinal, int actualDay) {
            calls.add(new Call(ordinal, actualDay));
            return delegate.afterFailure(ordinal, actualDay);
        }
    }

    private static final Billing.InvoiceId FIRST = new Billing.InvoiceId("s", 0);
    private static final Billing.InvoiceId NEXT = new Billing.InvoiceId("s", 30);
    private static final Billing.InvoiceId LAST = new Billing.InvoiceId("s", 9970);

    private static Billing.Engine engine(Spy spy, Billing.RetryPreset preset) {
        return new Billing.Engine(new Billing.Config(Billing.Revision.b2, preset,
            Map.of("basic", new Billing.PlanPrices(new java.util.TreeMap<>(Map.of(0, new Billing.Price("v", 11)))))), spy);
    }
    private static Map<String, Object> send(Billing.Engine engine, String step, String op, String key, Billing.Write payload) {
        return engine.accept(new Billing.Request(step, op, new Billing.Identity("test", key), payload));
    }
    private static void start(Billing.Engine engine) {
        check(send(engine, "start", "start", "start", new Billing.Start("s", "basic", false)).containsKey("result"));
    }
    private static void advance(Billing.Engine engine, int day) {
        var key = "d" + day;
        check(send(engine, key, "advance", key, new Billing.Advance(day)).containsKey("result"));
    }
    private static Map<String, Object> attempt(Billing.Engine engine, Billing.InvoiceId id,
                                                String step, String key, Billing.Decision decision) {
        return send(engine, step, "attempt", key, new Billing.Attempt(id, decision));
    }
    private static Billing.InvoiceView invoice(Map<String, Object> receipt) {
        check(receipt.containsKey("result"));
        return (Billing.InvoiceView) receipt.get("result");
    }
    private static void check(boolean yes) {
        if (!yes) throw new AssertionError("policy spy invariant");
    }
    private static void checkReplay(Map<String, Object> original, Map<String, Object> replay) {
        check(!original.get("step").equals(replay.get("step")));
        for (var k : original.keySet())
            if (!k.equals("step")) check(original.get(k).equals(replay.get(k)));
    }
    private static void chronology(Billing.RetryPreset preset, int limit) {
        var spy = new Spy(preset.policy());
        var engine = engine(spy, preset);
        var failure = Billing.Decision.failure;
        var success = Billing.Decision.success;
        start(engine);
        var unknown = attempt(engine, FIRST, "unknown", "unknown", failure);
        check(unknown.get("error").equals("unknown_invoice"));
        advance(engine, 42);
        check(spy.calls.isEmpty());
        checkReplay(unknown, attempt(engine, FIRST, "reject_replay", "unknown", failure));
        var accepted = attempt(engine, FIRST, "first", "first", failure);
        check(invoice(accepted).next_due_day() == 43);
        var early = attempt(engine, FIRST, "before_due", "before_due", failure);
        check(early.get("error").equals("not_due"));
        advance(engine, 49);
        checkReplay(early, attempt(engine, FIRST, "early_replay", "before_due", failure));
        var second = invoice(attempt(engine, FIRST, "second", "second", failure));
        if (limit == 3) {
            check(second.next_due_day() == 51);
            advance(engine, 59);
            check(invoice(attempt(engine, FIRST, "third", "third", failure)).state() == Billing.InvoiceState.exhausted);
            check(spy.calls.equals(List.of(new Call(1,42), new Call(2,49), new Call(3,59))));
        } else {
            check(second.state() == Billing.InvoiceState.exhausted);
            check(spy.calls.equals(List.of(new Call(1,42), new Call(2,49))));
        }
        checkReplay(accepted, attempt(engine, FIRST, "old_replay", "first", failure));
        check(attempt(engine, FIRST, "first_conflict", "first", success).get("error").equals("key_conflict"));
        check(attempt(engine, FIRST, "terminal", "terminal", failure).get("error").equals("terminal_invoice"));
        advance(engine, 60);
        check(invoice(attempt(engine, NEXT, "success", "success", success)).state() == Billing.InvoiceState.paid);
        check(spy.calls.size() == limit);  // successes, advances, replay and rejections never invoke policy
    }
    private static void guard(Billing.RetryPolicy policy) {
        var spy = new Spy(policy);
        var engine = engine(spy, Billing.RetryPreset.retry3);
        advance(engine, 9970);
        start(engine);
        advance(engine, 10000);
        var failure = Billing.Decision.failure;
        var original = attempt(engine, LAST, "bounded", "bounded", failure);
        var terminal = invoice(original);
        check(terminal.state() == Billing.InvoiceState.exhausted);
        check(terminal.next_due_day() == null && terminal.attempts().getFirst().next_due_day() == null);
        checkReplay(original, attempt(engine, LAST, "bounded_replay", "bounded", failure));
        check(spy.calls.equals(List.of(new Call(1,10000))));
    }

    public static void main(String[] args) {
        chronology(Billing.RetryPreset.retry3, 3);
        chronology(Billing.RetryPreset.retry2, 2);
        guard(Billing.RetryPreset.retry3.policy()); // 10001, outside supported horizon
        guard((ordinal, day) -> new Billing.NextDue(day)); // not strictly later
        guard((ordinal, day) -> new Billing.NextDue(Integer.MIN_VALUE)); // out of range
        System.out.println("typed retry-policy substitution + chronology, replay, and schedule spy: PASS");
    }
}
