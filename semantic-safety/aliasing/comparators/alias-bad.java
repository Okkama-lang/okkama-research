class Example {
    record Counter(int value) {
        Counter increment() { return new Counter(value + 1); }
    }
    public static void main(String[] args) {
        var original = new Counter(2);
        var alias = original;
        alias.value = 3;
        var updated = original.increment();
        System.out.println(alias.value() + " " + updated.value());
    }
}
