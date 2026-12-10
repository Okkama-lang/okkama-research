interface RetryPolicy {
    int delay(int ordinal);
}
