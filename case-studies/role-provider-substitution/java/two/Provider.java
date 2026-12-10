final class Provider implements RetryPolicy {
    public int delay(int ordinal) {
        return switch (ordinal) {
            case 1 -> 1;
            case 2 -> -1;
            default -> -1;
        };
    }
}
