import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;

final class Reservation {
    record Interval(int start, int end) {
        boolean valid() { return 0 <= start && start < end && end <= 24; }
        boolean overlaps(Interval other) {
            return start < other.end && other.start < end;
        }
    }
    record Result(String status, Interval interval) {
        Result(String status) { this(status, null); }
    }
    static final class Schedule {
        private final Map<String, Interval> bookings = new HashMap<>();

        Result get(String id) {
            var found = bookings.get(id);
            return found == null ? new Result("unknown") : new Result("found", found);
        }

        Result cancel(String id) {
            return new Result(bookings.remove(id) == null ? "unknown" : "cancelled");
        }

        Result place(String id, Interval proposed, boolean moving) {
            boolean found = bookings.containsKey(id);
            if (moving && !found) return new Result("unknown");
            if (!moving && found) return new Result("duplicate");
            if (!proposed.valid()) return new Result("invalid_interval");
            boolean overlap = bookings.entrySet().stream().anyMatch(
                entry -> !entry.getKey().equals(id) && entry.getValue().overlaps(proposed));
            if (overlap) return new Result("overlap");
            bookings.put(id, proposed);
            return new Result(moving ? "moved" : "booked", proposed);
        }
    }

    // op, id and statuses are transport-validated ASCII with no escapes.
    static String receipt(String op, String id, Result result) {
        String fields = result.interval() == null ? "" :
            ",\"start\":" + result.interval().start() + ",\"end\":" + result.interval().end();
        return "{\"op\":\"" + op + "\",\"id\":\"" + id + "\",\"status\":\"" +
            result.status() + "\"" + fields + "}";
    }

    public static void main(String[] args) throws Exception {
        var schedule = new Schedule();
        try (var in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8))) {
            for (String line; (line = in.readLine()) != null;) {
                var parts = line.split(" ");
                var op = parts[0];
                var id = parts[1];
                var result = switch (op) {
                    case "get" -> schedule.get(id);
                    case "cancel" -> schedule.cancel(id);
                    case "book", "move" -> schedule.place(id,
                        new Interval(Integer.parseInt(parts[2]), Integer.parseInt(parts[3])),
                        op.equals("move"));
                    default -> throw new IllegalArgumentException("invalid validated op");
                };
                System.out.println(receipt(op, id, result));
            }
        }
    }
}
