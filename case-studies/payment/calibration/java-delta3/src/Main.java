import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.BufferedReader;
import java.io.BufferedWriter;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.OutputStreamWriter;
import java.nio.charset.StandardCharsets;

/** JSONL adapter; expects the calibration harness to validate command envelopes. */
final class Main {
    public static void main(String[] args) throws IOException {
        RefundPolicy policy;
        try {
            policy = RefundPolicies.select(args);
        } catch (IllegalArgumentException ex) {
            System.err.println(ex.getMessage());
            System.exit(2);
            return;
        }
        var json = new ObjectMapper();
        var ledger = new PaymentLedger(policy);
        try (var input = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
             var output = new BufferedWriter(new OutputStreamWriter(System.out, StandardCharsets.UTF_8))) {
            for (String line; (line = input.readLine()) != null;) {
                var row = json.readTree(line);
                var outcome = ledger.submit(command(row));
                var response = json.valueToTree(outcome);
                var envelope = json.createObjectNode().put("step", text(row, "step"));
                response.fields().forEachRemaining(field -> envelope.set(field.getKey(), field.getValue()));
                output.write(json.writeValueAsString(envelope));
                output.newLine();
            }
        }
    }

    private static PaymentLedger.Command command(JsonNode row) {
        return switch (text(row, "op")) {
            case "authorize" -> new PaymentLedger.Authorize(text(row, "payment"), text(row, "key"),
                number(row, "at"), number(row, "amount"), row.required("approved").booleanValue());
            case "capture" -> new PaymentLedger.Capture(text(row, "payment"), text(row, "key"),
                number(row, "at"), number(row, "amount"));
            case "refund" -> new PaymentLedger.Refund(text(row, "payment"), text(row, "key"),
                number(row, "at"), number(row, "amount"));
            case "expire" -> new PaymentLedger.Expire(text(row, "payment"), text(row, "key"), number(row, "at"));
            case "summary" -> new PaymentLedger.ReadSummary(text(row, "payment"));
            case "timeline" -> new PaymentLedger.ReadTimeline(text(row, "payment"));
            case "summaries" -> new PaymentLedger.ReadSummaries();
            default -> throw new IllegalArgumentException("operation not supported in baseline");
        };
    }

    private static String text(JsonNode row, String name) { return row.required(name).textValue(); }
    private static long number(JsonNode row, String name) { return row.required(name).longValue(); }
}
