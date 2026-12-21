"""Ruby backend: eval registry and data tables for packages/ruby (conventions C-NAME-1, C-NAME-3, C-OPT-1).

Writes lib/brasil_interface/registry.rb (function id to [call taking JSON args and options, option
names]) and lib/brasil_interface/tables.rb (the data blocks of the contracts, never retyped). The
domain modules, the eval program and the RBS signatures in packages/ruby/sig are hand-written; Steep
checks them against the generated files.
"""

import json

from tools.codegen import model, names

OUT = "packages/ruby/lib/brasil_interface"
MAGIC = "# frozen_string_literal: true"


def module(d: model.Domain) -> str:
    """Return the Ruby module name of a domain."""
    return names.pascal(d.id)


def method(f: model.Function) -> str:
    """C-NAME-3: a predicate drops `is` and ends in `?`."""
    if f.kind == "predicate":
        return names.snake(names.strip_is(f.op)) + "?"
    return names.snake(f.op)


def entry(d: model.Domain, f: model.Function) -> str:
    """One registry line. Dispatch is public_send: Steep cannot check a splat into a fixed-arity method."""
    args = ["*args"] if f.params else []
    if f.options:
        args.append("**opts")
    lam = ", ".join(["args" if f.params else "_args", "opts" if f.options else "_opts"])
    call = f"{module(d)}.public_send({', '.join([f':{method(f)}', *args])})"
    opts = " ".join(names.snake(o.name) for o in f.options)
    return f'    "{f.id}" => [->({lam}) {{ {call} }}, %w[{opts}]]'


def registry(domains: list[model.Domain]) -> str:
    """Return registry.rb: every function of every domain, in spec order."""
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
            "  }",
            "  REGISTRY.freeze",
            "end",
            "",
        ]
    )


def row(key: str, v: object, *, last: bool) -> str:
    """Return one table row.

    An empty list gets a type assertion: Steep cannot type a bare [] with no expected type.
    The comma goes before the comment.
    """
    sep = "" if last else ","
    if isinstance(v, list) and not v:
        return f"      {json.dumps(key)} => []{sep} #: Array[String]"
    return f"      {json.dumps(key)} => {json.dumps(v, ensure_ascii=False)}{sep}"


def tables(domains: list[model.Domain]) -> str:
    """Return tables.rb: one frozen constant per data block of every domain."""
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
            items = list(block["values"].items())
            rows = [row(k, v, last=i == len(items) - 1) for i, (k, v) in enumerate(items)]
            out += [f"    {const} = {{", *rows, "    }", f"    {const}.each_value(&:freeze).freeze"]
    out += ["  end", "end", ""]
    return "\n".join(out)


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Return the two generated files, keyed by path."""
    return {
        f"{OUT}/registry.rb": registry(domains),
        f"{OUT}/tables.rb": tables(domains),
    }
