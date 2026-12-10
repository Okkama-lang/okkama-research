import java.util.HashMap;
import java.util.Map;

class Example {
    public static void main(String[] args) {
        var original = Map.of("regular", 2);
        var alias = original;
        try {
            alias.put("regular", 3);
            throw new AssertionError("Map.of allowed replacement");
        } catch (UnsupportedOperationException expected) {
            System.out.println("UnsupportedOperationException");
        }
        var copy = new HashMap<>(original);
        copy.put("regular", 3);
        var updated = Map.copyOf(copy);
        System.out.println(alias.get("regular") + " " + updated.get("regular"));
    }
}
