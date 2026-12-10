"""Small, direct occupancy model. No candidate code is used."""
import json
import sys

slots = [None] * 24
for line in sys.stdin:
    op, who, *args = line.split()
    old = [i for i, current in enumerate(slots) if current == who]
    receipt = {"op": op, "id": who}
    if op == "get":
        receipt["status"] = "found" if old else "unknown"
        if old:
            receipt.update(start=old[0], end=old[-1] + 1)
    elif op == "cancel":
        receipt["status"] = "cancelled" if old else "unknown"
        for i in old:
            slots[i] = None
    else:
        start, end = map(int, args)
        if op == "book" and old:
            receipt["status"] = "duplicate"
        elif op == "move" and not old:
            receipt["status"] = "unknown"
        elif not 0 <= start < end <= len(slots):
            receipt["status"] = "invalid_interval"
        elif any(slots[i] not in (None, who) for i in range(start, end)):
            receipt["status"] = "overlap"
        else:
            for i in old:
                slots[i] = None
            for i in range(start, end):
                slots[i] = who
            receipt.update(status={"book": "booked", "move": "moved"}[op],
                           start=start, end=end)
    print(json.dumps(receipt))
