"""Named properties (contract-format.md §7) as checks over an eval-protocol `call`.

A property case names one function; the property uses that function's domain.
Inputs: the case args when given, plus values drawn from the domain's own `generate`. A property that had no
input to check (every `parse` failed, say) does not hold: it would prove nothing.
"""

from collections.abc import Callable

from tools.conformance.evalproc import JSON, Call

DRAWS = 100
NOTHING = "nothing to check"  # what a check returns for an input it says nothing about

type Fn = Callable[[str], str]
type Check = Callable[[Call, Fn, JSON], str | None]


def check(call: Call, name: str, fn_id: str, args: list[JSON], opts: dict[str, JSON]) -> str | None:
    """None if the property `name` holds for `fn_id`, else the reason."""
    domain = fn_id.partition(".")[0]

    def fn(op: str) -> str:
        return f"{domain}.{op}"

    if name == "generateIsValid":
        return generate_is_valid(call, fn, fn_id, opts)
    inputs = list(args) + [call(fn("generate"), [], {}).get("returns") for _ in range(DRAWS)]
    if name == "allSameRejected":
        return all_same_rejected(call, fn)
    if name not in CHECKS:
        return f"unknown property {name}"
    checked = 0
    for x in inputs:
        reason = NOTHING if x is None else CHECKS[name](call, fn, x)
        if reason == NOTHING:
            continue
        if reason is not None:
            return reason
        checked += 1
    return None if checked else f"{name}: {NOTHING} in {len(inputs)} inputs"


def generate_is_valid(call: Call, fn: Fn, gen_id: str, opts: dict[str, JSON]) -> str | None:
    """Every generated value is valid. A `uf` option also goes to isValid after the value (ie.isValid takes the UF)."""
    extra = [opts["uf"]] if "uf" in opts else []
    for _ in range(DRAWS):
        r = call(gen_id, [], opts)
        if "returns" not in r:
            return f"generate gave {r}"
        v = call(fn("isValid"), [r["returns"], *extra], {})
        if v != {"returns": True}:
            return f"isValid({r['returns']!r}) gave {v}"
    return None


def format_parse_round_trip(call: Call, fn: Fn, x: JSON) -> str | None:
    """Check that parse(format(parse(x))) equals parse(x)."""
    p = call(fn("parse"), [x], {})
    if "returns" not in p:
        return NOTHING
    f = call(fn("format"), [p["returns"]], {})
    back = call(fn("parse"), [f.get("returns")], {}) if "returns" in f else f
    if back != p:
        return f"parse(format(parse({x!r}))) gave {back}, want {p}"
    return None


def valid_iff_valid_formatted(call: Call, fn: Fn, x: JSON) -> str | None:
    """Check that isValid agrees on x and on its formatted form."""
    f = call(fn("format"), [x], {})
    if "returns" not in f:
        return NOTHING
    if call(fn("isValid"), [x], {}) != call(fn("isValid"), [f["returns"]], {}):
        return f"isValid differs for {x!r} and {f['returns']!r}"
    return None


def normalisation_idempotent(call: Call, fn: Fn, x: JSON) -> str | None:
    """Check that parse of its own result changes nothing."""
    p = call(fn("parse"), [x], {})
    if "returns" not in p:
        return NOTHING
    if call(fn("parse"), [p["returns"]], {}) != p:
        return f"parse not idempotent on {x!r}"
    return None


def strict_implies_permissive(call: Call, fn: Fn, x: JSON) -> str | None:
    """Check that a value valid in strict mode is valid in permissive mode."""
    s = call(fn("isValid"), [x], {"mode": "strict"})
    if s != {"returns": True}:
        return NOTHING
    if call(fn("isValid"), [x], {"mode": "permissive"}) != s:
        return f"{x!r} valid in strict but not permissive"
    return None


def all_same_rejected(call: Call, fn: Fn) -> str | None:
    """No string of one repeated digit, 1 to 15 long, is valid."""
    for d in "0123456789":
        for n in range(1, 16):
            if call(fn("isValid"), [d * n], {}) == {"returns": True}:
                return f"{d * n} accepted"
    return None


CHECKS: dict[str, Check] = {
    "formatParseRoundTrip": format_parse_round_trip,
    "validIffValidFormatted": valid_iff_valid_formatted,
    "normalisationIdempotent": normalisation_idempotent,
    "strictImpliesPermissive": strict_implies_permissive,
}
