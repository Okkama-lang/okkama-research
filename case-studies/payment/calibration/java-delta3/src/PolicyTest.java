import java.util.ArrayList;
import java.util.List;

public final class PolicyTest {
    private static void same(Object expected, Object actual) {
        if (!expected.equals(actual))
            throw new AssertionError("Expected " + expected + ", got " + actual);
    }

    private static PaymentLedger.Refund refund(String key, long at, long amount) {
        return new PaymentLedger.Refund("p", key, at, amount);
    }

    private static PaymentLedger.Failed failure(PaymentLedger.Error e) {
        return new PaymentLedger.Failed(e);
    }

    private static void verifyVariant(String[] args, boolean allow31) {
        var policy = RefundPolicies.select(args);
        same(true, policy.allows(30));
        same(allow31, policy.allows(31));
        var calls = new ArrayList<Long>();
        var ledger = new PaymentLedger(amount -> {
            calls.add(amount);
            return policy.allows(amount);
        });
        var unknown = refund("unknown", 1, 30);
        var early = refund("early", 2, 30);
        same(failure(PaymentLedger.Error.unknown_payment), ledger.submit(unknown));
        same(new PaymentLedger.Changed("p", PaymentLedger.Status.authorized),
            ledger.submit(new PaymentLedger.Authorize("p", "a", 1, 100, true)));
        same(failure(PaymentLedger.Error.invalid_state), ledger.submit(early));
        same(new PaymentLedger.Captured("p", PaymentLedger.Status.captured, 100),
            ledger.submit(new PaymentLedger.Capture("p", "c", 2, 100)));
        same(failure(PaymentLedger.Error.unknown_payment), ledger.submit(unknown));
        same(failure(PaymentLedger.Error.invalid_state), ledger.submit(early));
        same(failure(PaymentLedger.Error.exceeds_remaining), ledger.submit(refund("over", 3, 101)));
        same(failure(PaymentLedger.Error.invalid_amount), ledger.submit(refund("zero", 3, 0)));
        var deniedOrAccepted = allow31
            ? new PaymentLedger.Refunded("p", PaymentLedger.Status.refunded, 31)
            : failure(PaymentLedger.Error.policy_denied);
        same(deniedOrAccepted, ledger.submit(refund("try31", 4, 31)));
        same(deniedOrAccepted, ledger.submit(refund("try31", 4, 31)));
        var edge = new PaymentLedger.Refunded("p", PaymentLedger.Status.refunded, 30);
        same(edge, ledger.submit(refund("edge", 4, 30)));
        same(failure(PaymentLedger.Error.key_conflict), ledger.submit(refund("edge", 5, 30)));
        same(failure(PaymentLedger.Error.key_conflict), ledger.submit(refund("edge", 4, 29)));
        same(edge, ledger.submit(refund("edge", 4, 30)));
        same(List.of(31L, 30L), calls);
        var summary = (PaymentLedger.Summary) ledger.submit(new PaymentLedger.ReadSummary("p"));
        var timeline = (PaymentLedger.Timeline) ledger.submit(new PaymentLedger.ReadTimeline("p"));
        same(allow31 ? 61L : 30L, summary.summary().refunded());
        same(allow31 ? 4 : 3, timeline.timeline().size());
        same(PaymentLedger.Status.partially_refunded, summary.summary().state());
    }

    public static void main(String[] args) {
        verifyVariant(new String[0], true);
        verifyVariant(new String[]{"--refund-policy", "allow-eligible"}, true);
        verifyVariant(new String[]{"--refund-policy", "per-refund-limit"}, false);
        try {
            RefundPolicies.select(new String[]{"--refund-policy", "unknown"});
            throw new AssertionError("unknown policy must not fall back");
        } catch (IllegalArgumentException expected) {
            same("unknown refund policy: unknown", expected.getMessage());
        }
        System.out.println("PASS: Java guard/replay spy and both policies");
    }
}
