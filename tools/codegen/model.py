"""Load catalog + contracts into one model that every language backend renders from.

Contracts come from spec/domains/<d>/contract.json, or spec-draft/ until the spec
has them (feedback F1). Only catalog functions with status `ship` whose domain has
a contract are in the model.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOMAINS = ["cpf", "cnpj", "pis", "cnh", "voterId", "renavam"]


def contract_path(domain: str) -> Path:
    for base in ("spec/domains", "spec-draft/domains"):
        p = ROOT / base / domain / "contract.json"
        if p.exists():
            return p
    raise FileNotFoundError(f"no contract for {domain}")


@dataclass
class Option:
    name: str
    type: str  # canonical type: bool, enum<a,b>, ...
    default: object

    @property
    def enum_values(self) -> list[str]:
        return self.type[5:-1].split(",") if self.type.startswith("enum<") else []


@dataclass
class Function:
    id: str
    domain: str
    op: str
    kind: str
    params: list[dict]
    options: list[Option]
    returns: str
    errors: list[str]
    summary: dict
    rules: list[str]
    provenance: str
    mcp_tool: str
    cli: str


@dataclass
class Domain:
    id: str
    contract: dict
    functions: list[Function] = field(default_factory=list)
    types: dict = field(default_factory=dict)


def load() -> list[Domain]:
    catalog = json.loads((ROOT / "spec/catalog/catalog.json").read_text())
    by_id = {f["id"]: f for f in catalog["functions"]}
    out = []
    for d in DOMAINS:
        c = json.loads(contract_path(d).read_text())
        dom = Domain(d, c, types=c.get("types", {}))
        for op, f in c["functions"].items():
            cat = by_id[f"{d}.{op}"]
            if cat["status"] != "ship":
                continue
            if cat["kind"] != f["kind"]:
                raise SystemExit(f"{d}.{op}: contract kind {f['kind']} != catalog kind {cat['kind']}")
            dom.functions.append(
                Function(
                    id=f"{d}.{op}",
                    domain=d,
                    op=op,
                    kind=f["kind"],
                    params=f["params"],
                    options=[Option(o["name"], o["type"], o["default"]) for o in f.get("options", [])],
                    returns=f["returns"]["type"],
                    errors=f["errors"],
                    summary=f["summary"],
                    rules=f["rules"],
                    provenance=cat["provenance"],
                    mcp_tool=cat["mcpTool"],
                    cli=cat["cli"],
                )
            )
        out.append(dom)
    return out


def cases(domain: str) -> list[dict]:
    c = json.loads(contract_path(domain).read_text())
    return sorted(c["cases"], key=lambda x: x["id"])
