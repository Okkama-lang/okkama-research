class Example {
    enum Delivery { QUEUED, SENT }

    static int code(Delivery state) {
        return switch (state) {
            case QUEUED -> 0;
        };
    }

    public static void main(String[] args) {
        System.out.println(code(Delivery.SENT));
    }
}
