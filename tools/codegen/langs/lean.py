"""Lean backend: the contract `data` tables as verify/Brasil/Generated/Data.lean.

Each table is a list of pairs in namespace Brasil.Generated, named <domain><Key>
(voterIdUfCodes). The model reads it; no Lean file retypes a table.
"""

import json

import main
import model
import names

OUT = "verify/Brasil/Generated/Data.lean"


def lean_value(v: object) -> str:
    if isinstance(v, list):
        return "[" + ", ".join(json.dumps(x, ensure_ascii=False) for x in v) + "]"
    return json.dumps(v, ensure_ascii=False)


def render(domains: list[model.Domain]) -> dict[str, str]:
    out = [f"-- {main.HEADER}", "", "namespace Brasil.Generated", ""]
    for d in domains:
        for key, table in d.contract.get("data", {}).items():
            values = table["values"]
            is_list = any(isinstance(v, list) for v in values.values())
            ty = "List (String × List String)" if is_list else "List (String × String)"
            pairs = [f"({json.dumps(k)}, {lean_value(v)})" for k, v in values.items()]
            out.append(f"/-- {table['rule']} -/")
            out.append(f"def {names.camel(d.id)}{names.pascal(key)} : {ty} :=")
            out.append("  [ " + ",\n    ".join(pairs) + " ]")
            out.append("")
    out.append("end Brasil.Generated")
    return {OUT: "\n".join(out) + "\n"}
