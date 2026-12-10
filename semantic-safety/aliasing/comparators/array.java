import java.util.ArrayList;
import java.util.List;

class Example {
    public static void main(String[] args) {
        // A Java array aliases its mutable element storage.
        int[] array = {2};
        int[] arrayAlias = array;
        arrayAlias[0] = 3;
        System.out.println("array alias: " + array[0]);

        // A Java library equivalent can instead choose an unmodifiable list.
        var original = List.of(2);
        var alias = original;
        try {
            alias.set(0, 3);
            throw new AssertionError("List.of allowed replacement");
        } catch (UnsupportedOperationException expected) {
            System.out.println("UnsupportedOperationException");
        }
        var copy = new ArrayList<>(original);
        copy.add(3);
        var updated = List.copyOf(copy);
        System.out.println(alias.size() + " " + updated.size() + " " + updated.get(1));
    }
}
