final class Provider implements RetryPolicy {
    public int delay(int ordinal) {
        return switch (ordinal) {
            case 1 -> 1;
            case 2 -> 0;
            default -> -1;
        };
    }
}
