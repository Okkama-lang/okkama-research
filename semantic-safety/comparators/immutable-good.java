class Example {
    record Counter(int value) {
        int increment() {
            return value + 1;
        }
    }

    public static void main(String[] args) {
        System.out.println(new Counter(2).increment());
    }
}
