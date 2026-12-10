"""Bounded abstract model of proposed #1348, not the 0.7.4 compiler."""
from dataclasses import dataclass
from itertools import product

@dataclass(frozen=True)
class Outcome:
    tag: str
    payload: object = None

DOMAIN = (
    Outcome("pending"),
    Outcome("accepted", ("opaque role value", 1)),
    Outcome("accepted", ("opaque role value", 2)),
    Outcome("rejected", "a"),
    Outcome("rejected", "b"),
)
SUPPORT = {"pending": (), "accepted": (False,), "rejected": (True,)}

def admissible(rhs_kind, rhs_tag):
    eligible = (SUPPORT[rhs_tag],) if rhs_kind == "explicit" else SUPPORT.values()
    return all(all(fields) for fields in eligible)

def run(x, rhs, rhs_kind, negate=False, effects=None):
    if not admissible(rhs_kind, rhs.tag):
        raise TypeError("uncomparable")
    steps = [] if effects is None else effects
    steps.extend(("left operand", "right operand", "tag"))
    equal = x.tag == rhs.tag
    if equal and SUPPORT[x.tag]:
        steps.append("payload")
        if not SUPPORT[x.tag][0]:
            raise AssertionError("uncomparable payload visited")
        equal = x.payload == rhs.payload
    return (not equal) if negate else equal

n = k = 0
for a,b,form,ne in product(DOMAIN,DOMAIN,("explicit","expression"),(False,True)):
    steps = []
    try:
        got = run(a,b,form,ne,steps)
    except TypeError:
        assert form == "expression" or b.tag == "accepted"
        assert not steps
        k += 1
        continue
    want = a.tag == b.tag and (b.tag == "pending" or a.payload == b.payload)
    assert got == (not want if ne else want)
    assert steps[:3] == ["left operand","right operand","tag"]
    assert ("payload" in steps) == (a.tag == b.tag == "rejected")
    n += 1
print(f"model: {n} eligible observations, {k} static exclusions")
