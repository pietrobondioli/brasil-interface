"""Elixir backend: eval dispatch and data tables for packages/elixir (conventions C-NAME-1, C-SIG).

Writes registry.ex for both Mix projects, the index (function id to domain module, one line per area), and
registry/<domain>.ex, one module per domain with its calls (function id to call, plus the option names and types the
eval adapter converts from JSON). One file per domain keeps two pull requests that add different domains apart.
It writes data.ex for the core one (the `data` blocks of the contracts, e.g. the
voter ID UF table), with one module per large table. A call to a function the library lacks, or with the
wrong arity, is a compile warning, so `--warnings-as-errors` checks the signatures. Hand-written domain
code, the eval adapter and wire.ex (a struct from its JSON object) are not generated.
"""

import json

from tools.codegen import model, names

# The folder of each project's files, and the module its registry sits in.
PACKAGES = {
    "core": ("packages/elixir/lib/brasil_interface", "BrasilInterface"),
    "apis": ("packages/elixir/apis/lib/brasil_interface/apis", "BrasilInterface.Apis"),
}
COPYRIGHT = "# Copyright 2023-2026 Pietro Bondioli"
WIDTH = 98  # mix format's line length
# How the adapter reads an option that is not an enum. A time is written in seconds and passed in milliseconds.
OPTION_TYPES = {"bool": ":boolean", "int": ":seconds"}


def module(d: model.Domain) -> str:
    """Return the Elixir module name of a domain."""
    return names.module("elixir", d.id)


def fn_name(f: model.Function) -> str:
    """C-NAME-3: a predicate drops `is` and ends in `?`; every other function is snake_case."""
    if f.kind == "predicate":
        return names.snake(names.strip_is(f.op)) + "?"
    return names.snake(f.op)


def fit(head: str, items: list[str], tail: str, room: int = WIDTH) -> list[str]:
    """Return `head items tail` on one line when it fits in `room` columns, else one item per line."""
    one = f"{head}{', '.join(items)}{tail}"
    if len(one) <= room:
        return [one]
    indent = " " * (len(head) - len(head.lstrip()))
    commas = [","] * (len(items) - 1) + [""]
    return [head, *(f"{indent}  {x}{c}" for x, c in zip(items, commas, strict=True)), f"{indent}{tail}"]


def options_tuple(params: int, spec: list[str]) -> list[str]:
    """Return the `{:ok, {call, params, options}}` result on one line, or in mix format's layout when it is wider."""
    one = f"    {{:ok, {{call, {params}, [{', '.join(spec)}]}}}}"
    if len(one) <= WIDTH:
        return [one]
    commas = [","] * (len(spec) - 1) + [""]
    return [
        "    {:ok,",
        f"     {{call, {params},",
        "      [",
        *(f"        {x}{c}" for x, c in zip(spec, commas, strict=True)),
        "      ]}}",
    ]


def option_spec(o: model.Option) -> str:
    """Return how the adapter reads an option: a type, or the list of allowed atoms of an enum."""
    if o.enum_values:
        return "[" + ", ".join(f":{v}" for v in o.enum_values) + "]"
    return OPTION_TYPES.get(o.type, ":string")


def clause(d: model.Domain, f: model.Function) -> list[str]:
    """Return the `fetch/1` clause that maps one function id to its library call and options."""
    params = [names.snake(p["name"]) for p in f.params]
    records: list[str] = []
    for p in f.params:
        name, record = names.snake(p["name"]), model.record_name(p["type"])
        if record is not None:
            # CpfInfo is Cpf.Info: the domain module already says it.
            struct = f"{module(d)}.{record.removeprefix(names.pascal(d.id))}"
            records.append(f'      {name} = Wire.record("{f.id}", {struct}, {name})')
    opt = "o" if f.options else "_o"
    call = f"{module(d)}.{fn_name(f)}({', '.join([*params, *(['o'] if f.options else [])])})"
    head = f"    call = fn [{', '.join(params)}], {opt} ->"
    lines = [f"{head} {call} end"]
    if records or len(lines[0]) > WIDTH:
        lines = [head, *records, f"      {call}", "    end"]
    spec = [f"{names.snake(o.name)}: {option_spec(o)}" for o in f.options]
    result = options_tuple(len(f.params), spec)
    # mix format puts a blank line between two statements when either one spans several lines.
    gap = [""] if len(lines) > 1 or len(result) > 1 else []
    return [
        f'  def fetch("{f.id}") do',
        *lines,
        *gap,
        *result,
        "  end",
        "",
    ]


def domain_file(namespace: str, d: model.Domain) -> str:
    """Return registry/<domain>.ex: the module with one `fetch/1` clause per function of a domain."""
    body = [line for f in d.functions for line in clause(d, f)]
    wire = [f"  alias {namespace}.Wire"] if any("Wire.record(" in line for line in body) else []
    lines = [
        COPYRIGHT,
        f"# {model.HEADER}",
        f"defmodule {namespace}.Registry.{module(d)} do",
        "  @moduledoc false",
        "",
        f"  alias BrasilInterface.{module(d)}",
        *wire,
        "",
        f"  @spec fetch(String.t()) :: {namespace}.Registry.entry()",
        *body,
        "  def fetch(_id), do: :error",
        "end",
        "",
    ]
    return "\n".join(lines)


def registry(namespace: str, domains: list[model.Domain]) -> str:
    """Return registry.ex: the lookup by function id and the domain ids. The calls are in registry/<domain>.ex."""
    return "\n".join(
        [
            COPYRIGHT,
            f"# {model.HEADER}",
            f"defmodule {namespace}.Registry do",
            "  @moduledoc false",
            "  # Eval dispatch: function id to call, number of arguments, and the options the JSON adapter converts.",
            "",
            "  @type option :: {atom(), :boolean | :string | :seconds | [atom()]}",
            "  @type entry :: {:ok, {(list(), keyword() -> term()), arity(), [option()]}} | :error",
            "",
            "  # Domain id to the module below that holds its calls.",
            "  @names %{",
            *(f'    "{d.id}" => "{module(d)}"{"," if d is not domains[-1] else ""}' for d in domains),
            "  }",
            "  @domains Map.new(@names, fn {id, name} -> {id, Module.concat(__MODULE__, name)} end)",
            "",
            "  @spec fetch(String.t()) :: entry()",
            "  def fetch(id) do",
            '    [domain | _op] = String.split(id, ".")',
            "",
            "    case @domains do",
            "      %{^domain => registry} -> registry.fetch(id)",
            "      _other -> :error",
            "    end",
            "  end",
            "",
            "  @spec domains() :: [String.t()]",
            "  def domains, do: Map.keys(@names)",
            "end",
            "",
        ]
    )


def literal(v: object) -> str:
    """Return a table value as Elixir source: a string, a list of strings, or nil."""
    return "nil" if v is None else json.dumps(v, ensure_ascii=False)


def table_function(name: str, table: model.KeyTable | model.RowTable) -> list[str]:
    """Return the function that gives one table: a map by key, or a list of rows. An absent cell is nil."""
    if isinstance(table, model.KeyTable):
        lists = any(isinstance(v, list) for v in table.values.values())
        spec = f"%{{String.t() => {'[String.t()]' if lists else 'String.t()'}}}"
        opening, closing = "%{", "}"
        rows = [[f"      {literal(k)} => {literal(v)}"] for k, v in table.values.items()]
    else:
        spec = "[[String.t() | nil]]" if any(None in r for r in table.rows) else "[[String.t()]]"
        opening, closing = "[", "]"
        last = len(table.rows) - 1
        # A row before the last one is followed by a comma, and mix format counts that column too.
        rows = [
            fit("      [", [literal(c) for c in r], "]", WIDTH - (1 if i < last else 0))
            for i, r in enumerate(table.rows)
        ]
    body = [line for row in rows[:-1] for line in [*row[:-1], f"{row[-1]},"]]
    return [
        "  @doc false",
        f"  @spec {name}() :: {spec}",
        f"  def {name} do",
        f"    {opening}",
        *body,
        *rows[-1],
        f"    {closing}",
        "  end",
        "",
    ]


def data_module(namespace: str, body: list[str]) -> str:
    """Return a module of table functions."""
    return "\n".join(
        [
            COPYRIGHT,
            f"# {model.HEADER}",
            f"defmodule {namespace} do",
            "  @moduledoc false",
            "  # Tables from the contracts' `data` blocks (generated, never typed by hand).",
            "",
            *body[:-1],
            "end",
            "",
        ]
    )


def data(namespace: str, domains: list[model.Domain]) -> dict[str, str]:
    """Return data.ex with one function per table (`voter_id_uf_codes`), and a module per large table."""
    small: list[str] = []
    out: dict[str, str] = {}
    for d in domains:
        for key, table in d.tables.items():
            name = f"{names.snake(d.id)}_{names.snake(key)}"
            if isinstance(table, model.RowTable) and table.large:
                mod = f"{namespace}.Data.{names.pascal(d.id)}{names.pascal(key)}"
                out[f"data/{name}.ex"] = data_module(mod, table_function("rows", table))
            else:
                small += table_function(name, table)
    return {"data.ex": data_module(f"{namespace}.Data", small), **out}


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Return the generated files of both projects, keyed by path."""
    out: dict[str, str] = {}
    for package, (path, namespace) in PACKAGES.items():
        own = [d for d in domains if d.package == package]
        files = {"registry.ex": registry(namespace, own)}
        files.update({f"registry/{names.snake(d.id)}.ex": domain_file(namespace, d) for d in own})
        if any(d.tables for d in own):
            files.update(data(namespace, own))
        out.update({f"{path}/{name}": text for name, text in files.items()})
    return out
