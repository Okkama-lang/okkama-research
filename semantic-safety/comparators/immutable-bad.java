class Example {
    record Counter(int value) {
        int increment() {
            this.value = value + 1;
            return value;
        }
    }

    public static void main(String[] args) {
        System.out.println(new Counter(2).increment());
    }
}
