"""Elixir backend: eval dispatch and data tables for packages/elixir (conventions C-NAME-1, C-SIG).

Writes lib/brasil_interface/registry.ex (function id to call, plus the option names and enum atoms
the eval adapter converts from JSON) and lib/brasil_interface/data.ex (the `data` blocks of the
contracts, e.g. the voter ID UF table). A call to a function the library lacks, or with the wrong
arity, is a compile warning, so `--warnings-as-errors` checks the signatures. Hand-written domain
code and the eval adapter are not generated.
"""

import json

from tools.codegen import model, names

OUT = "packages/elixir/lib/brasil_interface"
COPYRIGHT = "# Copyright 2023-2026 Pietro Bondioli"


def module(d: model.Domain) -> str:
    return names.pascal(d.id)


def fn_name(f: model.Function) -> str:
    """C-NAME-3: a predicate drops `is` and ends in `?`; every other function is snake_case."""
    if f.kind == "predicate":
        return names.snake(names.strip_is(f.op)) + "?"
    return names.snake(f.op)


def option_spec(o: model.Option) -> str:
    """`:boolean`, or the list of allowed atoms for an enum option."""
    return ":boolean" if o.type == "bool" else "[" + ", ".join(f":{v}" for v in o.enum_values) + "]"


def clause(d: model.Domain, f: model.Function) -> list[str]:
    arg = "[v]" if f.params else "[]"
    opt = "o" if f.options else "_o"
    call_args = (["v"] if f.params else []) + (["o"] if f.options else [])
    call = f"{module(d)}.{fn_name(f)}({', '.join(call_args)})"
    spec = ", ".join(f"{names.snake(o.name)}: {option_spec(o)}" for o in f.options)
    return [
        f'  def fetch("{f.id}") do',
        f"    {{:ok, {{fn {arg}, {opt} -> {call} end, [{spec}]}}}}",
        "  end",
        "",
    ]


def registry(domains: list[model.Domain]) -> str:
    aliases = ", ".join(sorted(module(d) for d in domains))
    body = [line for d in domains for f in d.functions for line in clause(d, f)]
    return "\n".join(
        [
            COPYRIGHT,
            f"# {model.HEADER}",
            "defmodule BrasilInterface.Registry do",
            "  @moduledoc false",
            "  # Eval dispatch: function id to call, and the options the JSON adapter converts.",
            "",
            f"  alias BrasilInterface.{{{aliases}}}",
            "",
            *body,
            "  def fetch(_id), do: :error",
            "end",
            "",
        ]
    )


def data(domains: list[model.Domain]) -> str:
    """One function per contract `data` table: `<domain>_<table>`, e.g. voter_id_uf_codes."""
    body: list[str] = []
    for d in domains:
        for table, block in d.contract.get("data", {}).items():
            entries = [f"      {json.dumps(k)} => {json.dumps(v)}" for k, v in block["values"].items()]
            body += [
                "  @doc false",
                f"  def {names.snake(d.id)}_{names.snake(table)} do",
                "    %{",
                ",\n".join(entries),
                "    }",
                "  end",
                "",
            ]
    return "\n".join(
        [
            COPYRIGHT,
            f"# {model.HEADER}",
            "defmodule BrasilInterface.Data do",
            "  @moduledoc false",
            "  # Tables from the contracts' `data` blocks (generated, never typed by hand).",
            "",
            *body[:-1],
            "end",
            "",
        ]
    )


def render(domains: list[model.Domain]) -> dict[str, str]:
    return {
        f"{OUT}/registry.ex": registry(domains),
        f"{OUT}/data.ex": data(domains),
    }
