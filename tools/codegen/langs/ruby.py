"""Ruby backend: eval registry and data tables for packages/ruby (conventions C-NAME-1, C-NAME-3, C-OPT-1).

Writes lib/brasil_interface/registry.rb (function id to [call taking JSON args and options, option
names]) and lib/brasil_interface/tables.rb (the data blocks of the contracts, never retyped). The
domain modules and the eval program are hand-written. Ruby has no compile-time signature check here,
so there are no signature pins.
"""

import json

from tools.codegen import model, names

OUT = "packages/ruby/lib/brasil_interface"
MAGIC = "# frozen_string_literal: true"


def module(d: model.Domain) -> str:
    return names.pascal(d.id)


def method(f: model.Function) -> str:
    """C-NAME-3: a predicate drops `is` and ends in `?`."""
    if f.kind == "predicate":
        return names.snake(names.strip_is(f.op)) + "?"
    return names.snake(f.op)


def entry(d: model.Domain, f: model.Function) -> str:
    args = ["*args"] if f.params else []
    if f.options:
        args.append("**opts")
    lam = ", ".join(["args" if f.params else "_args", "opts" if f.options else "_opts"])
    call = f"{module(d)}.{method(f)}" + (f"({', '.join(args)})" if args else "")
    opts = " ".join(names.snake(o.name) for o in f.options)
    return f'    "{f.id}" => [->({lam}) {{ {call} }}, %w[{opts}]]'


def registry(domains: list[model.Domain]) -> str:
    entries = ",\n".join(entry(d, f) for d in domains for f in d.functions)
    return "\n".join(
        [
            MAGIC,
            "",
            f"# {model.HEADER}",
            "",
            "module BrasilInterface",
            "  # Eval dispatch: function id to [call, option names] (generated, see tools/codegen/langs/ruby.py).",
            "  REGISTRY = {",
            entries,
            "  }.freeze",
            "end",
            "",
        ]
    )


def rb(v: object) -> str:
    """Ruby literal for a data value. Lists are frozen too, so a caller cannot change the shared table."""
    text = json.dumps(v, ensure_ascii=False)
    return text + ".freeze" if isinstance(v, list) else text


def tables(domains: list[model.Domain]) -> str:
    out = [
        MAGIC,
        "",
        f"# {model.HEADER}",
        "",
        "module BrasilInterface",
        "  # Data blocks of the spec contracts (generated).",
        "  module Tables",
    ]
    for d in domains:
        for key, block in d.contract.get("data", {}).items():
            const = f"{names.upper_snake(d.id)}_{names.upper_snake(key)}"
            rows = ",\n".join(f"      {json.dumps(k)} => {rb(v)}" for k, v in block["values"].items())
            out += [f"    {const} = {{", rows, "    }.freeze"]
    out += ["  end", "end", ""]
    return "\n".join(out)


def render(domains: list[model.Domain]) -> dict[str, str]:
    return {
        f"{OUT}/registry.rb": registry(domains),
        f"{OUT}/tables.rb": tables(domains),
    }
