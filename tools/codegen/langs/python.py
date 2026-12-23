"""Python backend: eval dispatch, signature pins and data tables for packages/python (C-NAME-1, C-SIG).

Writes, in both packages, brasil_interface and brasil_interface_apis: _registry.py, the index that joins
the areas (function id -> call taking JSON args and options, plus the option names), _registry_<domain>.py
with the entries of one domain, and _pins_<domain>.py with every public signature of one domain (checked by
pyright strict; pyright finds the files itself, so there is no index). One file per domain keeps two pull
requests that add different domains out of each other's files. The data tables stay in the first package.
Hand-written domain code, the eval adapter and _json.py (records from and to JSON) are not generated. The
output is already in ruff's layout.
"""

import json
import unicodedata

from tools.codegen import model, names

# Where each package keeps its modules, and its import name.
PACKAGES = {
    "core": ("packages/python/src/brasil_interface", "brasil_interface"),
    "apis": ("packages/python/apis/src/brasil_interface_apis", "brasil_interface_apis"),
}
COPYRIGHT = "# Copyright 2023-2026 Pietro Bondioli"
LINE_LENGTH = 100  # ruff line-length in pyproject.toml
SCALARS = {"string": "str", "bool": "bool", "int": "int", "decimal": "str", "date": "str", "uf": "str"}


def module(d: model.Domain) -> str:
    """Return the Python module name of a domain."""
    return names.snake(d.id)


def imports(package: str, modules: list[str]) -> str:
    """Return the import line for the given modules of one package."""
    return "\n".join(fit(f"from {package} import ", sorted(modules), "", parens=True))


def fit(head: str, items: list[str], tail: str, *, parens: bool = False) -> list[str]:
    """Return `head(items)tail` on one line, or one item per line when it is too long. `parens` adds them then."""
    one = f"{head}{', '.join(items)}{tail}"
    if len(one) <= LINE_LENGTH:
        return [one]
    indent = " " * (len(head) - len(head.lstrip()))
    opening, closing = ("(", ")") if parens else ("", "")
    return [head + opening, *(f"{indent}    {x}," for x in items), f"{indent}{closing}{tail}"]


def static_type(o: model.Option) -> str:
    """Return the signature type of an option. Only a bool, an enum and a time have a default of their own."""
    if o.type == "bool":
        return "bool"
    if o.enum_values:
        return "Literal[" + ", ".join(json.dumps(v) for v in o.enum_values) + "]"
    return "float" if o.type == "int" else "str | None"


def default(o: model.Option) -> str:
    """Return the Python source of an option's default. A text without one, and a client's own text, is None."""
    if static_type(o) == "str | None":
        return "None"
    return str(o.default) if isinstance(o.default, bool | int) else json.dumps(o.default)


def py_type(d: model.Domain, t: str) -> str:
    """Return the Python type of a parameter or a result."""
    if t in SCALARS:
        return SCALARS[t]
    item = model.inner(t, "list")
    if item is not None:
        return f"list[{py_type(d, item)}]"
    item = model.inner(t, "optional")
    if item is not None:
        return f"{py_type(d, item)} | None"
    name = model.record_name(t)
    if name is None:
        msg = f"python backend: no Python type for {t} in {d.id}"
        raise SystemExit(msg)
    return f"{module(d)}.{name}"


def argument(d: model.Domain, f: model.Function, p: model.Param, i: int) -> str:
    """Return the expression that reads argument i. A record is built from its JSON object."""
    name = model.record_name(p["type"])
    return f"a[{i}]" if name is None else f'record("{f.id}", {module(d)}.{name}, a[{i}])'


def entry(d: model.Domain, f: model.Function) -> list[str]:
    """Return the registry entry of one function: a pair of its call and its option names, read by Entry."""
    args = [argument(d, f, p, i) for i, p in enumerate(f.params)] + (["**o"] if f.options else [])
    a = "a" if f.params else "_a"
    o = "o" if f.options else "_o"
    call = f"lambda {a}, {o}: {module(d)}.{names.snake(f.op)}({', '.join(args)})"
    opts = ", ".join(json.dumps(x.name) for x in f.options) + ("," if len(f.options) == 1 else "")
    return [f'    "{f.id}": (', f"        {call},", f"        ({opts}),", "    ),"]


# The annotation of every area's ENTRIES, wrapped the way ruff format wraps it.
ENTRIES_TYPE = [
    "ENTRIES: Final[",
    "    Mapping[str, tuple[Callable[[Sequence[Any], Mapping[str, Any]], object], tuple[str, ...]]]",
    "] = {",
]


def registry_area(d: model.Domain) -> str:
    """Return _registry_<domain>.py: the entries of one domain, read by the index."""
    package = PACKAGES[d.package][1]
    takes_record = any(model.record_name(p["type"]) for f in d.functions for p in f.params)
    entries = [line for f in d.functions for line in entry(d, f)]
    return "\n".join(
        [
            COPYRIGHT,
            f"# {model.HEADER}",
            f'"""Eval dispatch for the {d.id} area (generated, see tools/codegen/langs/python.py)."""',
            "",
            "from collections.abc import Callable, Mapping, Sequence",
            "from typing import Any, Final",
            "",
            imports(package, [module(d)]),
            *([f"from {package}._json import record"] if takes_record else []),
            "",
            *ENTRIES_TYPE,
            *entries,
            "}",
            "",
        ]
    )


def registry(package: str, areas: list[model.Domain]) -> str:
    """Return _registry.py: the Entry type, and the entries of every area, one line per area."""
    modules = [f"_registry_{module(d)}" for d in areas]
    return "\n".join(
        [
            COPYRIGHT,
            f"# {model.HEADER}",
            '"""Eval dispatch: function id to call (generated, see tools/codegen/langs/python.py)."""',
            "",
            "from collections.abc import Callable, Mapping, Sequence",
            "from dataclasses import dataclass",
            "from typing import Any, Final",
            "",
            imports(package, modules),
            "",
            "",
            "@dataclass(frozen=True, slots=True)",
            "class Entry:",
            '    """One function: how to call it, and the spec names of the options it takes."""',
            "",
            "    call: Callable[[Sequence[Any], Mapping[str, Any]], object]",
            "    options: Sequence[str]",
            "",
            "",
            "REGISTRY: Final[Mapping[str, Entry]] = {",
            *(f"    **{{k: Entry(*v) for k, v in {m}.ENTRIES.items()}}," for m in modules),
            "}",
            "",
        ]
    )


def pin(d: model.Domain, f: model.Function) -> list[str]:
    """Return the Protocol class and the pin assignment for one function."""
    stem = names.pascal(d.id) + names.pascal(f.op)
    head = ["self", *(f"{names.snake(p['name'])}: {py_type(d, p['type'])}" for p in f.params)]
    if f.params:
        head.append("/")
    if f.options:
        head.append("*")
        head += [f"{names.snake(o.name)}: {static_type(o)} = {default(o)}" for o in f.options]
    name = f"{names.snake(d.id)}_{names.snake(f.op)}"
    target = f"{module(d)}.{names.snake(f.op)}"
    assign = f"pin_{name}: Pin{stem} = {target}"
    # Too long for one line: wrap the value in parentheses, as ruff format does.
    assignment = [assign] if len(assign) <= LINE_LENGTH else [f"pin_{name}: Pin{stem} = (", f"    {target}", ")"]
    return [
        f"class Pin{stem}(Protocol):",
        f'    """Signature of {f.id}. pyright checks the library against it."""',
        "",
        *fit("    def __call__(", head, f") -> {py_type(d, f.returns)}:"),
        '        """Call the function."""',
        "        ...",
        "",
        "",
        *assignment,
        "",
        "",
    ]


def pins(d: model.Domain) -> str:
    """Return the text of _pins_<domain>.py, one domain's signature pins."""
    body = [line for f in d.functions for line in pin(d, f)]
    enums = any(o.enum_values for f in d.functions for o in f.options)
    return "\n".join(
        [
            COPYRIGHT,
            f"# {model.HEADER}",
            f'"""Signature pins of {d.id} (generated), checked by pyright."""',
            "",
            f"from typing import {'Literal, ' if enums else ''}Protocol",
            "",
            imports(PACKAGES[d.package][1], [module(d)]),
            "",
            "",
            *body[:-1],
        ]
    )


def literal(v: object) -> str:
    """Return a table cell as Python source: a string, or None, quoted as ruff format quotes it."""
    if v is None:
        return "None"
    if isinstance(v, str) and '"' in v and "'" not in v:
        text = "'" + v.replace("\\", "\\\\") + "'"
    else:
        text = json.dumps(v, ensure_ascii=False)
    # RUF001 reads a dash and the right single quote as ASCII look-alikes, so they are written as escapes.
    return "".join(
        f"\\u{ord(c):04x}" if not c.isascii() and (c == "\u2019" or unicodedata.category(c) == "Pd") else c
        for c in text
    )


def key_table(name: str, table: model.KeyTable) -> list[str]:
    """Return a table read by key as a dict: VOTER_ID_UF_CODES = {"01": "SP", ...}."""
    rows = [f"    {literal(k)}: {literal(v)}," for k, v in table.values.items()]
    return [f"# {table.rule}", f"{name} = {{", *rows, "}", ""]


def split_cell(text: str) -> list[str]:
    """Return a long text as literals that each fit a line, cut after a space. The value does not change."""
    pieces: list[str] = []
    rest = text
    while len(literal(rest)) > LINE_LENGTH - 14:
        # The longest prefix that ends after a space and fits, measured as written (escapes included).
        cut = max(
            (i + 1 for i, c in enumerate(rest) if c == " " and len(literal(rest[: i + 1])) <= LINE_LENGTH - 14),
            default=0,
        )
        if cut == 0:
            break
        pieces.append(literal(rest[:cut]))
        rest = rest[cut:]
    return [*pieces, literal(rest)]


def row_lines(row: str, cells: list[str | list[str] | None]) -> list[str]:
    """Return one row: on one line if it fits, else one cell per line (long cells split by split_cell)."""
    items = [literal(c) for c in cells]
    one = f"    {row}({', '.join(items)}),"
    if len(one) <= LINE_LENGTH:
        return [one]
    lines = [f"    {row}("]
    for item, cell in zip(items, cells, strict=True):
        if len(item) + 9 <= LINE_LENGTH:
            lines.append(f"        {item},")
        else:
            lines += ["        (", *(f"            {piece}" for piece in split_cell(str(cell))), "        ),"]
    return [*lines, "    ),"]


def row_table(name: str, row: str, table: model.RowTable) -> list[str]:
    """Return a table of rows as a tuple of NamedTuples. An absent cell is None."""
    fields: list[str] = []
    for i, column in enumerate(table.columns):
        absent = any(r[i] is None for r in table.rows)
        base = "list[str]" if model.is_list_column(table, i) else "str"
        fields.append(f"    {names.snake(column)}: {base}{' | None' if absent else ''}")
    return [
        "",
        f"class {row}(NamedTuple):",
        f'    """One row of {name}."""',
        "",
        *fields,
        "",
        "",
        f"# {table.rule}",
        f"{name}: Final[tuple[{row}, ...]] = (",
        *(line for r in table.rows for line in row_lines(row, r)),
        ")",
        "",
    ]


def data_file(body: list[str]) -> str:
    """Return a module of data tables."""
    typing = ["from typing import Final, NamedTuple", ""] if "NamedTuple" in "".join(body) else []
    return "\n".join(
        [
            COPYRIGHT,
            f"# {model.HEADER}",
            '"""Data tables of the contracts (generated, see tools/codegen/langs/python.py)."""',
            "",
            *typing,
            *body,
        ]
    )


def data(domains: list[model.Domain]) -> dict[str, str]:
    """Return _data.py, and one module per large table, which only its own domain imports (C-VER-3)."""
    small: list[str] = []
    out: dict[str, str] = {}
    for d in domains:
        for key, table in d.tables.items():
            name = f"{names.upper_snake(d.id)}_{names.upper_snake(key)}"
            if isinstance(table, model.KeyTable):
                small += key_table(name, table)
                continue
            lines = row_table(name, f"{names.pascal(d.id)}{names.pascal(key)}Row", table)
            if table.large:
                out[f"_data_{name.lower()}.py"] = data_file(lines)
            else:
                small += lines
    return {"_data.py": data_file(small), **out}


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Return the text of every generated file, keyed by path."""
    out: dict[str, str] = {}
    for package, (path, import_name) in PACKAGES.items():
        own = [d for d in domains if d.package == package]
        areas = [d for d in own if d.functions]
        files = {"_registry.py": registry(import_name, areas)}
        for d in areas:
            files[f"_registry_{module(d)}.py"] = registry_area(d)
            files[f"_pins_{module(d)}.py"] = pins(d)
        if any(d.tables for d in own):
            files.update(data(own))
        out.update({f"{path}/{name}": text for name, text in files.items()})
    return out
