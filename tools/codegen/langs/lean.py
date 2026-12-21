"""Lean backend: the contract `data` tables as proofs/Brasil/Generated/Data.lean.

Each table read by key is a list of pairs in namespace Brasil.Generated, named <domain><Key>
(voterIdUfCodes). The model reads it; no Lean file retypes a table. Row tables are left out:
only the pilot domains have them, and no Lean model covers those.
"""

import json

from tools.codegen import model, names

OUT = "proofs/Brasil/Generated/Data.lean"
LIST_TYPE = "List (String \u00d7 List String)"
PAIR_TYPE = "List (String \u00d7 String)"


def lean_value(v: str | list[str]) -> str:
    """Render one data value as a Lean literal: a string, or a list of strings."""
    if isinstance(v, list):
        return "[" + ", ".join(json.dumps(x, ensure_ascii=False) for x in v) + "]"
    return json.dumps(v, ensure_ascii=False)


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Render every data table of every domain into one Lean module."""
    out = [f"-- {model.HEADER}", "", "namespace Brasil.Generated", ""]
    for d in domains:
        for key, table in d.tables.items():
            if isinstance(table, model.RowTable):
                continue
            values = table.values
            is_list = any(isinstance(v, list) for v in values.values())
            ty = LIST_TYPE if is_list else PAIR_TYPE
            pairs = [f"({json.dumps(k)}, {lean_value(v)})" for k, v in values.items()]
            out.append(f"/-- {table.rule} -/")
            out.append(f"def {names.camel(d.id)}{names.pascal(key)} : {ty} :=")
            out.append("  [ " + ",\n    ".join(pairs) + " ]")
            out.append("")
    out.append("end Brasil.Generated")
    return {OUT: "\n".join(out) + "\n"}
