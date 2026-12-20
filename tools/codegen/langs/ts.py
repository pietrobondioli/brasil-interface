"""TypeScript backend: eval dispatch and signature pins for packages/ts (conventions C-NAME-1, C-SIG).

Writes packages/ts/src/generated/registry.ts (function id -> native call with JSON adapters) and
pins.ts (every public signature, and every options literal, checked by tsc). Hand-written domain
code is not generated. The output must pass `biome format`, so lines stay under 100 columns.
"""

import json

import main
import model
import names

OUT = "packages/ts/src/generated"
SCALARS = {"string": "string", "bool": "boolean", "int": "number", "decimal": "string", "date": "string", "uf": "string"}


def ts_type(t: str, d: model.Domain) -> str:
    if t in SCALARS:
        return SCALARS[t]
    if t.startswith("record<"):
        return f"{names.camel(d.id)}.{t[7:-1]}"
    raise SystemExit(f"ts backend: no TypeScript type for {t} in {d.id}")


def ns(d: model.Domain) -> str:
    return names.camel(d.id)


def options_type(d: model.Domain, f: model.Function) -> str:
    return f"{ns(d)}.{names.pascal(f.op)}Options"


def arrow_params(f: model.Function) -> str:
    """Only the parameters the body uses, so tsc's noUnusedParameters stays quiet."""
    a = "a" if f.params else ("_a" if f.options else "")
    parts = [x for x in (a, "o" if f.options else "") if x]
    return f"({', '.join(parts)})"


def registry_entry(d: model.Domain, f: model.Function) -> str:
    args = [f"a[{i}] as {ts_type(p['type'], d)}" for i, p in enumerate(f.params)]
    if f.options:
        args.append(f"o as {options_type(d, f)}")
    return f'  "{f.id}": {arrow_params(f)} => {ns(d)}.{f.op}({", ".join(args)}),'


def registry(domains: list[model.Domain]) -> str:
    imports = [f'import * as {ns(d)} from "../domains/{d.id}.js";' for d in domains]
    entries = [registry_entry(d, f) for d in domains for f in d.functions]
    declared = [
        f'  "{f.id}": [{", ".join(json.dumps(o.name) for o in f.options)}],'
        for d in domains
        for f in d.functions
    ]
    return "\n".join(
        [
            f"// {main.HEADER}",
            *imports,
            "",
            "type Entry = (a: readonly unknown[], o: unknown) => unknown;",
            "",
            "export const registry: Readonly<Record<string, Entry>> = {",
            *entries,
            "};",
            "",
            "/** The option names each function declares (C-OPT-1): any other key is invalid_argument. */",
            "export const declaredOptions: Readonly<Record<string, readonly string[]>> = {",
            *declared,
            "};",
            "",
        ]
    )


def pins(d: model.Domain, f: model.Function) -> list[str]:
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
    imports = [f'import * as {ns(d)} from "../domains/{d.id}.js";' for d in domains]
    body = [line for d in domains for f in d.functions for line in pins(d, f)]
    return "\n".join([f"// {main.HEADER}", *imports, "", *body, ""])


def data_file(domains: list[model.Domain]) -> str:
    """Every `data` table of every contract (contract-format §5), one exported constant each."""
    out = [f"// {main.HEADER}", ""]
    for d in domains:
        for key, table in d.contract.get("data", {}).items():
            values = table["values"]
            kind = "readonly string[]" if any(isinstance(v, list) for v in values.values()) else "string"
            out.append(f"// {table['rule']}")
            out.append(f"export const {names.camel(d.id)}{names.pascal(key)}: Readonly<Record<string, {kind}>> = {{")
            out += [f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}," for k, v in values.items()]
            out += ["};", ""]
    return "\n".join(out)


def render(domains: list[model.Domain]) -> dict[str, str]:
    return {
        f"{OUT}/registry.ts": registry(domains),
        f"{OUT}/pins.ts": pin_file(domains),
        f"{OUT}/data.ts": data_file(domains),
    }
