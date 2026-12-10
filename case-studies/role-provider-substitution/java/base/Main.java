class Main {
    public static void main(String[] args) {
        var bills = new Billing();
        var policy = new Provider();
        for (int ordinal : new int[]{1, 2, 3})
            System.out.println(bills.schedule(policy, ordinal, 30));
    }
}
