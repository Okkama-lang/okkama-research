final class Billing {
    int schedule(RetryPolicy policy, int ordinal, int day) {
        int delay = policy.delay(ordinal);
        return delay < 0 ? 0 : day + delay;
    }
}
