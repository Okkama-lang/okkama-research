import java.util.Map;
import java.util.TreeMap;

/** Test-only direct checks: non-monotone lookup order and immutable configuration. */
final class CatalogProbe {
    public static void main(String[] args) {
        var old = new Billing.Price("z-old", 40);
        var recent = new Billing.Price("a-new", 70);
        var source = new TreeMap<>(Map.of(5, old, 13, recent));
        var plan = new Billing.PlanPrices(source);

        source.put(0, new Billing.Price("unexpected", 1));
        source.clear();
        try {
            plan.history().put(8, recent);
            throw new AssertionError("catalog permits mutation through its view");
        } catch (UnsupportedOperationException expected) {
            // Expected: the selected policy can never see mutable catalog data.
        }

        check(plan.effectiveAt(30).orElseThrow().equals(recent));
        check(plan.effectiveAt(12).orElseThrow().equals(old));
        check(plan.effectiveAt(13).orElseThrow().equals(recent));
        check(plan.effectiveAt(4).isEmpty());
        check(plan.effectiveAt(5).orElseThrow().equals(old));
        check(plan.effectiveAt(0).isEmpty());
        System.out.println("typed catalog lookup in both directions + ownership: PASS");
    }

    private static void check(boolean yes) {
        if (!yes) throw new AssertionError("effective-day catalog invariant");
    }
}
