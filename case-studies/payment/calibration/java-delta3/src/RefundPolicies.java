/** Production configuration: both selected policies are pure functions of the amount. */
final class RefundPolicies {
    private static final RefundPolicy ALLOW_ELIGIBLE = amount -> true;
    private static final RefundPolicy PER_REFUND_LIMIT = amount -> amount <= 30;

    private RefundPolicies() {}

    static RefundPolicy select(String[] args) {
        if (args.length == 0) return ALLOW_ELIGIBLE;
        if (args.length != 2 || !args[0].equals("--refund-policy"))
            throw new IllegalArgumentException("usage: Main [--refund-policy allow-eligible|per-refund-limit]");
        return switch (args[1]) {
            case "allow-eligible" -> ALLOW_ELIGIBLE;
            case "per-refund-limit" -> PER_REFUND_LIMIT;
            default -> throw new IllegalArgumentException("unknown refund policy: " + args[1]);
        };
    }
}
