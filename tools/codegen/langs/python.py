"""Python backend: eval dispatch and signature pins for packages/python (conventions C-NAME-1, C-SIG).

Writes src/brasil_interface/_registry.py (function id -> call taking JSON args and options, plus the
Python type of each option, so the eval adapter can reject unknown keys and wrong types) and
_pins.py (every public signature, checked by pyright strict). Hand-written domain code and the eval
adapter are not generated.
"""

import json

from tools.codegen import model, names

OUT = "packages/python/src/brasil_interface"
COPYRIGHT = "# Copyright 2023-2026 Pietro Bondioli"
LINE_LENGTH = 100  # ruff line-length in pyproject.toml
SCALARS = {"string": "str", "bool": "bool", "int": "int", "decimal": "str", "date": "str", "uf": "str"}


def module(d: model.Domain) -> str:
    """Return the Python module name of a domain."""
    return names.snake(d.id)


def imports(domains: list[model.Domain]) -> str:
    """Return the import line for the modules of the given domains."""
    return "from brasil_interface import " + ", ".join(sorted(module(d) for d in domains))


def runtime_type(o: model.Option) -> str:
    """Type the adapter checks the JSON value against. Enum values are strings; the library checks them (C-OPT-2)."""
    return "bool" if o.type == "bool" else "str"


def static_type(o: model.Option) -> str:
    """Return the signature type of an option: bool, or a Literal of its enum values."""
    if o.type == "bool":
        return "bool"
    return "Literal[" + ", ".join(json.dumps(v) for v in o.enum_values) + "]"


def returns(d: model.Domain, f: model.Function) -> str:
    """Return the Python return type of a function."""
    if f.returns in SCALARS:
        return SCALARS[f.returns]
    if f.returns.startswith("record<"):
        return f"{module(d)}.{f.returns[7:-1]}"
    msg = f"python backend: no Python type for {f.returns} in {f.id}"
    raise SystemExit(msg)


def call(d: model.Domain, f: model.Function) -> str:
    """Return the registry lambda that calls a function with JSON args and options."""
    args = [f"a[{i}]" for i in range(len(f.params))] + (["**o"] if f.options else [])
    a = "a" if f.params else "_a"
    o = "o" if f.options else "_o"
    return f"lambda {a}, {o}: {module(d)}.{names.snake(f.op)}({', '.join(args)})"


def entry(d: model.Domain, f: model.Function) -> str:
    """Return one registry line."""
    opts = ", ".join(f'"{o.name}": {runtime_type(o)}' for o in f.options)
    return f'    "{f.id}": Entry({call(d, f)}, {{{opts}}}),'


def registry(domains: list[model.Domain]) -> str:
    """Return the text of _registry.py."""
    entries = [entry(d, f) for d in domains for f in d.functions]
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
            imports(domains),
            "",
            "",
            "@dataclass(frozen=True, slots=True)",
            "class Entry:",
            '    """One function: how to call it, and the Python type of each option it takes."""',
            "",
            "    call: Callable[[Sequence[Any], Mapping[str, Any]], object]",
            "    options: Mapping[str, type]",
            "",
            "",
            "REGISTRY: Final[Mapping[str, Entry]] = {",
            *entries,
            "}",
            "",
        ]
    )


def default(o: model.Option) -> str:
    """Python source for an option's default: True/False, or a double-quoted string."""
    return str(o.default) if isinstance(o.default, bool) else json.dumps(o.default)


def pin(d: model.Domain, f: model.Function) -> list[str]:
    """Return the Protocol class and the pin assignment for one function."""
    stem = names.pascal(d.id) + names.pascal(f.op)
    head = ["self", *(f"{p['name']}: {SCALARS[p['type']]}" for p in f.params)]
    if f.params:
        head.append("/")
    if f.options:
        head.append("*")
        head += [f"{o.name}: {static_type(o)} = {default(o)}" for o in f.options]
    ret = returns(d, f)
    line = f"    def __call__({', '.join(head)}) -> {ret}:"
    if len(line) > LINE_LENGTH:
        line = "\n".join(["    def __call__(", *(f"        {h}," for h in head), f"    ) -> {ret}:"])
    return [
        f"class Pin{stem}(Protocol):",
        f'    """Signature of {f.id}. pyright checks the library against it."""',
        "",
        line,
        '        """Call the function."""',
        "        ...",
        "",
        "",
        f"pin_{names.snake(d.id)}_{names.snake(f.op)}: Pin{stem} = {module(d)}.{names.snake(f.op)}",
        "",
        "",
    ]


def pins(domains: list[model.Domain]) -> str:
    """Return the text of _pins.py."""
    body = [line for d in domains for f in d.functions for line in pin(d, f)]
    return "\n".join(
        [
            COPYRIGHT,
            f"# {model.HEADER}",
            '"""Signature pins (generated). Assigning each function to its pin lets pyright check it."""',
            "",
            "from typing import Literal, Protocol",
            "",
            imports(domains),
            "",
            "",
            *body[:-1],
        ]
    )


def table(d: model.Domain, key: str, block: model.DataTable) -> str:
    """One contract `data` table as a module-level dict: VOTER_ID_UF_CODES = {"01": "SP", ...}."""
    rows = [f"    {json.dumps(k)}: {json.dumps(v)}," for k, v in block["values"].items()]
    return "\n".join([f"# {block['rule']}", f"{names.upper_snake(d.id)}_{names.upper_snake(key)} = {{", *rows, "}", ""])


def data(domains: list[model.Domain]) -> str:
    """Return the text of _data.py."""
    tables = [table(d, key, block) for d in domains for key, block in d.contract.get("data", {}).items()]
    return "\n".join(
        [
            COPYRIGHT,
            f"# {model.HEADER}",
            '"""Data tables from the contracts `data` blocks (generated, see tools/codegen/langs/python.py)."""',
            "",
            *tables,
        ]
    )


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Return the text of every generated file, keyed by path."""
    return {
        f"{OUT}/_registry.py": registry(domains),
        f"{OUT}/_pins.py": pins(domains),
        f"{OUT}/_data.py": data(domains),
    }
