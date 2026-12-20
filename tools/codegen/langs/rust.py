"""Rust backend: the conformance dispatch and signature pins.

Writes packages/rust/conformance/src/generated.rs and the contract data tables in
packages/rust/core/src/generated_data.rs. The rest of packages/rust/core is hand-written.
The output must already be rustfmt-clean, because `make fmt` checks it and nothing
reformats it here.
"""

import json

from tools.codegen import names
from tools.codegen.model import HEADER, Domain, Function

OUT = "packages/rust/conformance/src/generated.rs"
DATA_OUT = "packages/rust/core/src/generated_data.rs"
WIDTH = 100


def module_of(d: Domain) -> str:
    """Return the Rust module name of a domain."""
    return names.snake(d.id)


def record_of(f: Function) -> str:
    """Return the record type named by a `record<...>` return type."""
    return f.returns[len("record<") : -1]


def ret_type(f: Function, m: str) -> str:
    """Return the Rust return type of a function's public signature."""
    if f.kind == "predicate":
        return "bool"
    if f.kind == "generate":
        return "String"
    if f.returns.startswith("record<"):
        return f"Result<{m}::{record_of(f)}, Error>"
    return "Result<String, Error>"


def pins(d: Domain) -> list[str]:
    """Return the signature pins of a domain: one per function, and one per options form."""
    m = module_of(d)
    out: list[str] = []
    for f in d.functions:
        params = ["&str"] * len(f.params)
        base = names.snake(f.op)
        out.append(f"const _: fn({', '.join(params)}) -> {ret_type(f, m)} = {m}::{base};")
        if f.options:
            opts = f"{m}::{names.pascal(f.op)}Options"
            sig = ", ".join([*params, opts])
            out.append(f"const _: fn({sig}) -> {ret_type(f, m)} = {m}::{base}_with;")
    return out


def option_lines(m: str, f: Function) -> list[str]:
    """Return the Rust lines that read a function's options from the request."""
    lines: list[str] = []
    for o in f.options:
        var = names.snake(o.name)
        if o.type == "bool":
            lines.append(f'let {var} = flag(opts, "{o.name}", {str(o.default).lower()})?;')
        elif o.enum_values:
            enum = f"{m}::{names.pascal(o.name)}"
            lines.append(f'let {var} = match choice(opts, "{o.name}", "{o.default}")? {{')
            lines += [f'    "{v}" => {enum}::{names.pascal(v)},' for v in o.enum_values]
            lines.append(f'    other => return Err(format!("option {o.name}={{other}} has no variant")),')
            lines.append("};")
        else:
            msg = f"{f.id}: option type {o.type} has no rust form"
            raise SystemExit(msg)
    return lines


def arm(m: str, f: Function) -> list[str]:
    """Return one match arm, relative indentation 0 (dispatch_fn indents it)."""
    args = [f"text(args, {i})?" for i in range(len(f.params))]
    fn = names.snake(f.op)
    pre = option_lines(m, f)
    if f.options:
        fields = ", ".join(names.snake(o.name) for o in f.options)
        pre.append(f"let options = {m}::{names.pascal(f.op)}Options {{ {fields} }};")
        call = f"{m}::{fn}_with({', '.join([*args, 'options'])})"
    else:
        call = f"{m}::{fn}({', '.join(args)})"
    if f.kind in ("predicate", "generate"):
        done = f"returns({call})"
    elif f.returns.startswith("record<"):
        pre.append(f"let result = {call};")
        done = f"outcome(result.map(|i| {names.snake(record_of(f))}_json(&i)))"
    else:
        done = f"outcome({call})"
    if not pre:
        return [f'"{f.op}" => Ok({done}),']
    return [f'"{f.op}" => {{', *[f"    {x}" for x in pre], f"    Ok({done})", "}"]


def signature(name: str, params: list[str], width_indent: int) -> list[str]:
    """Return a fn header, split one parameter per line when it does not fit WIDTH (rustfmt style)."""
    one = f"fn {name}({', '.join(params)}"
    if width_indent + len(one) + len(") -> Result<Value, String> {") <= WIDTH:
        return [one + ") -> Result<Value, String> {"]
    return [f"fn {name}(", *[f"    {p}," for p in params], ") -> Result<Value, String> {"]


def dispatch_fn(d: Domain) -> list[str]:
    """Return the dispatch function of a domain: one match arm per function."""
    m = module_of(d)
    has_args = any(f.params for f in d.functions)
    has_opts = any(f.options for f in d.functions)
    args = "args" if has_args else "_args"
    opts = "opts" if has_opts else "_opts"
    params = ["op: &str", f"{args}: &[Value]", f"{opts}: &Map<String, Value>"]
    lines = signature(f"dispatch_{m}", params, 0)
    lines.append("    match op {")
    for f in d.functions:
        lines += [f"        {x}" for x in arm(m, f)]
    lines += [f'        _ => Err(format!("unknown function {d.id}.{{op}}")),', "    }", "}", ""]
    return lines


def record_fns(d: Domain) -> list[str]:
    """Return the JSON adapter of every record type that a function returns."""
    m = module_of(d)
    out: list[str] = []
    returned = {record_of(f) for f in d.functions if f.returns.startswith("record<")}
    for name, fields in d.types.items():
        if name not in returned:
            continue
        pairs = ", ".join(f'"{k}": i.{names.snake(k)}' for k in fields)
        out += [f"fn {names.snake(name)}_json(i: &{m}::{name}) -> Value {{", f"    json!({{ {pairs} }})", "}", ""]
    return out


def data_file(domains: list[Domain]) -> str:
    """Return generated_data.rs: every `data` table of every contract (contract-format §5)."""
    out = [f"// {HEADER}", ""]
    for d in domains:
        for key, table in d.contract.get("data", {}).items():
            values = table["values"]
            ty = "&[(&str, &[&str])]" if any(isinstance(v, list) for v in values.values()) else "&[(&str, &str)]"
            name = names.upper_snake(f"{names.camel(d.id)}{names.pascal(key)}")
            out.append(f"/// {table['rule']}.")
            out.append(f"pub const {name}: {ty} = &[")
            out += [f"    ({json.dumps(k)}, {rs_value(v)})," for k, v in values.items()]
            out += ["];", ""]
    return "\n".join(out)


def rs_value(v: str | list[str]) -> str:
    """Return one data value as a Rust literal: a string, or a slice of strings."""
    if isinstance(v, list):
        return "&[" + ", ".join(json.dumps(x, ensure_ascii=False) for x in v) + "]"
    return json.dumps(v, ensure_ascii=False)


def render(domains: list[Domain]) -> dict[str, str]:
    """Render the conformance dispatch and the core data tables."""
    lines = [
        f"// {HEADER}",
        "",
        "use brasil_interface::{Error, cnh, cnpj, cpf, pis, renavam, voter_id};",
        "use serde_json::{Map, Value, json};",
        "",
        "use crate::protocol::{choice, flag, outcome, returns, text};",
        "",
        "// Signature pins: the public API must match the spec signatures.",
    ]
    lines += [p for d in domains for p in pins(d)]
    lines += [
        "",
        "/// Run one request (PROTOCOL.md). `Err` is a crash.",
        "pub fn dispatch(fn_id: &str, args: &[Value], opts: &Map<String, Value>) -> Result<Value, String> {",
        "    let (domain, op) = fn_id.split_once('.').unwrap_or((fn_id, \"\"));",
        "    match domain {",
    ]
    lines += [f'        "{d.id}" => dispatch_{module_of(d)}(op, args, opts),' for d in domains]
    lines += ['        _ => Err(format!("unknown function {fn_id}")),', "    }", "}", ""]
    for d in domains:
        lines += record_fns(d)
        lines += dispatch_fn(d)
    return {OUT: "\n".join(lines).rstrip("\n") + "\n", DATA_OUT: data_file(domains)}
