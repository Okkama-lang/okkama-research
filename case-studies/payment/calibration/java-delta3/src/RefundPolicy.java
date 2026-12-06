/** Called only for a fresh, positive, eligible amount within remaining captured funds. */
@FunctionalInterface
interface RefundPolicy {
    boolean allows(long amount);
}
