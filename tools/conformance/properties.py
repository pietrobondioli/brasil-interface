"""Named properties (contract-format.md §7) as checks over a `call(fn, args, options)` function.

`call` returns the eval-protocol response dict. A property case names one function;
the property uses that function's domain. Inputs: the case args when given, plus
values drawn from the domain's own `generate`.
"""

DRAWS = 100


def _ret(r):
    return r.get("returns") if "returns" in r else None


def check(call, case, ops):
    """None if the property holds, else the reason. `ops` = op names of the domain."""
    name = case["expect"]["property"]["name"]
    domain = case["fn"].split(".")[0]
    fn = lambda op: f"{domain}.{op}"  # noqa: E731
    opts = case.get("options", {})
    if name == "generateIsValid":
        for _ in range(DRAWS):
            r = call(case["fn"], [], opts)
            if "returns" not in r:
                return f"generate gave {r}"
            v = call(fn("isValid"), [r["returns"]], {})
            if v != {"returns": True}:
                return f"isValid({r['returns']!r}) gave {v}"
        return None
    inputs = list(case["args"]) + [_ret(call(fn("generate"), [], {})) for _ in range(DRAWS)]
    for x in inputs:
        if name == "formatParseRoundTrip":
            p = call(fn("parse"), [x], {})
            if "returns" not in p:
                continue
            f = call(fn("format"), [p["returns"]], {})
            back = call(fn("parse"), [_ret(f)], {}) if "returns" in f else f
            if back != p:
                return f"parse(format(parse({x!r}))) gave {back}, want {p}"
        elif name == "validIffValidFormatted":
            f = call(fn("format"), [x], {})
            if "returns" in f and call(fn("isValid"), [x], {}) != call(fn("isValid"), [f["returns"]], {}):
                return f"isValid differs for {x!r} and {f['returns']!r}"
        elif name == "normalisationIdempotent":
            p = call(fn("parse"), [x], {})
            if "returns" in p and call(fn("parse"), [p["returns"]], {}) != p:
                return f"parse not idempotent on {x!r}"
        elif name == "strictImpliesPermissive":
            s = call(fn("isValid"), [x], {"mode": "strict"})
            if s == {"returns": True} and call(fn("isValid"), [x], {"mode": "permissive"}) != s:
                return f"{x!r} valid in strict but not permissive"
        elif name == "allSameRejected":
            break
        else:
            return f"unknown property {name}"
    if name == "allSameRejected":
        for d in "0123456789":
            for n in range(1, 16):
                if call(fn("isValid"), [d * n], {}) == {"returns": True}:
                    return f"{d * n} accepted"
    return None
