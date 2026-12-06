"""Symmetric source extraction, after applying only the ordinary setup patch."""
import sys
from pathlib import Path
for name in ("cap", "projection"):
    root = Path(sys.argv[1]) / name
    main = root / "main.ok"
    wire = root / "wire.ok"
    data = main.read_text()
    summary_start = data.index('        if operation == "summaries"')
    id_start = data.index('        let id =', summary_start)
    member_start = data.index('        if operation == "summary" ||', id_start)
    write_start = data.index('        let write =', member_start)
    member = data[member_start:write_start]
    call = 'payment::Summary' if name == 'cap' else 'payment.summary()'
    suite = {
        "summary": f"""object SummaryConsumer {{
    SummaryConsumer();

    one(payment is Payment) is Json {{
        self.render({call});
    }}

    all(ledger is Ledger) is @Json {{
        ledger.summaries().map() -> summary {{
            self.render(summary);
        }};
    }}

""",
        "timeline": """object TimelineConsumer {
    TimelineConsumer();

    ordered(payment is Payment) is @Json {
        payment.timeline().map() -> event {
            self.render(event);
        };
    }

""",
    }
    text = wire.read_text()
    first = text.index('    summary_json(')
    second = text.index('    movement_json(')
    end = text.index('    write_json(')
    for category, source, old in (
        ('summary', text[first:second], 'summary_json'),
        ('timeline', text[second:end], 'movement_json'),
    ):
        source = source.replace(old+'(', 'render(', 1).replace('    render(', '    hidden render(', 1)
        source = source.replace('self.state_name(', 'Wire().state_name(')
        (root / f'{category}_consumer.ok').write_text(
            'module payment_pilot;\n\nimport "json" take Json, JsonField;\n\n'
            + suite[category] + source.rstrip() + '\n}\n'
        )
    wire.write_text(text[:first] + text[end:])
    (root / 'membership_consumer.ok').write_text('''module payment_pilot;

import "json" take Json, JsonField;

object MembershipConsumer {
    MembershipConsumer();

    read(ledger is Ledger, id is string, step is string, operation is string) is Json {
        match ledger.payment(id) {
            case Maybe.none {
                Json(JsonField("step", step), JsonField("error", "unknown_payment"));
            }
            case Maybe.some(payment) {
                if operation == "summary" {
                    Json(
                        JsonField("step", step),
                        JsonField("summary", SummaryConsumer().one(payment))
                    );
                }
                else {
                    let events = TimelineConsumer().ordered(payment);
                    Json(JsonField("step", step), JsonField("timeline", Json(items: events)));
                }
            }
        };
    }
}
''')
    assert 'wire.summary_json(' in member and 'wire.movement_json(' in member
    main.write_text(data[:summary_start] + '''        if operation == "summaries" {
            let summaries = SummaryConsumer().all(ledger);
            output.writeln(
                Json(JsonField("step", step), JsonField("summaries", Json(items: summaries)))
                    .string()
            );
            next;
        }
''' + data[id_start:member_start] + '''        if operation == "summary" || operation == "timeline" {
            let response = MembershipConsumer().read(ledger, id, step, operation);
            output.writeln(response.string());
            next;
        }
''' + data[write_start:])
