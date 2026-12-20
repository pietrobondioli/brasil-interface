"""TypeScript backend: eval dispatch and signature pins for packages/ts (conventions C-NAME-1, C-SIG).

Writes packages/ts/src/generated/registry.ts (function id -> native call with JSON adapters) and
pins.ts (every public signature, and every options literal, checked by tsc). Hand-written domain
code is not generated. The output must pass `biome format`, so lines stay under 100 columns.
"""

import json

from tools.codegen import model, names

OUT = "packages/ts/src/generated"
SCALARS = {
    "string": "string",
    "bool": "boolean",
    "int": "number",
    "decimal": "string",
    "date": "string",
    "uf": "string",
}


def ts_type(t: str, d: model.Domain) -> str:
    """Return the TypeScript type of a contract type, in the domain's namespace."""
    if t in SCALARS:
        return SCALARS[t]
    if t.startswith("record<"):
        return f"{names.camel(d.id)}.{t[7:-1]}"
    msg = f"ts backend: no TypeScript type for {t} in {d.id}"
    raise SystemExit(msg)


def ns(d: model.Domain) -> str:
    """Return the namespace a domain is imported as."""
    return names.camel(d.id)


def options_type(d: model.Domain, f: model.Function) -> str:
    """Return the TypeScript type of a function's options."""
    return f"{ns(d)}.{names.pascal(f.op)}Options"


def arrow_params(f: model.Function) -> str:
    """Return the arrow parameters a registry entry needs, so tsc's noUnusedParameters stays quiet."""
    a = "a" if f.params else ("_a" if f.options else "")
    parts = [x for x in (a, "o" if f.options else "") if x]
    return f"({', '.join(parts)})"


def registry_entry(d: model.Domain, f: model.Function) -> list[str]:
    """Return one registry entry: the declared option names (C-OPT-1) and the native call."""
    args = [f"a[{i}] as {ts_type(p['type'], d)}" for i, p in enumerate(f.params)]
    if f.options:
        args.append(f"o as {options_type(d, f)}")
    return [
        f'  "{f.id}": {{',
        f"    options: [{', '.join(json.dumps(o.name) for o in f.options)}],",
        f"    call: {arrow_params(f)} => {ns(d)}.{f.op}({', '.join(args)}),",
        "  },",
    ]


def registry(domains: list[model.Domain]) -> str:
    """Return registry.ts: function id -> declared option names and native call."""
    imports = [f'import * as {ns(d)} from "../domains/{d.id}.js";' for d in domains]
    entries = [line for d in domains for f in d.functions for line in registry_entry(d, f)]
    return "\n".join(
        [
            f"// {model.HEADER}",
            *imports,
            "",
            "/** One function: the option names it declares (any other key is invalid_argument) and its call. */",
            "interface Entry {",
            "  options: readonly string[];",
            "  call: (a: readonly unknown[], o: unknown) => unknown;",
            "}",
            "",
            "export const registry: Readonly<Record<string, Entry>> = {",
            *entries,
            "};",
            "",
        ]
    )


def pins(d: model.Domain, f: model.Function) -> list[str]:
    """Return the signature pin of one function, and its options literal when it has options."""
    stem = names.pascal(d.id) + names.pascal(f.op)
    params = [f"{p['name']}: {ts_type(p['type'], d)}" for p in f.params]
    if f.options:
        params.append(f"options?: {options_type(d, f)}")
    alias = f"Pin{stem}"
    out = [
        f"type {alias} = ({', '.join(params)}) => {ts_type(f.returns, d)};",
        f"export const pin{stem}: {alias} = {ns(d)}.{f.op};",
    ]
    if f.options:
        lit = ", ".join(f"{o.name}: {json.dumps(o.default)}" for o in f.options)
        out.append(f"export const opts{stem}: {options_type(d, f)} = {{ {lit} }};")
    return out


def pin_file(domains: list[model.Domain]) -> str:
    """Return pins.ts: every public signature, checked by tsc."""
    imports = [f'import * as {ns(d)} from "../domains/{d.id}.js";' for d in domains]
    body = [line for d in domains for f in d.functions for line in pins(d, f)]
    return "\n".join([f"// {model.HEADER}", *imports, "", *body, ""])


def data_file(domains: list[model.Domain]) -> str:
    """Return data.ts: every `data` table of every contract, one exported constant each."""
    out = [f"// {model.HEADER}", ""]
    for d in domains:
        for key, table in d.contract.get("data", {}).items():
            values = table["values"]
            kind = "readonly string[]" if any(isinstance(v, list) for v in values.values()) else "string"
            name = f"{names.camel(d.id)}{names.pascal(key)}"
            out.append(f"// {table['rule']}")
            out.append(f"export const {name} = {{")
            out += [f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}," for k, v in values.items()]
            out.append(f"}} as const satisfies Readonly<Record<string, {kind}>>;")
            out += [f"export type {names.pascal(name)}Key = keyof typeof {name};", ""]
    return "\n".join(out)


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Render the three generated TypeScript files."""
    return {
        f"{OUT}/registry.ts": registry(domains),
        f"{OUT}/pins.ts": pin_file(domains),
        f"{OUT}/data.ts": data_file(domains),
    }
