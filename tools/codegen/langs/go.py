"""Go backend: eval dispatch and signature pins for packages/go/brasilinterface (conventions C-NAME-1, C-SIG).

Writes packages/go/brasilinterface/internal/eval/generated.go: the function id -> native call registry with JSON
adapters, and one compile-time pin per public function, so a signature that drifts from the spec does not build.
Hand-written code (domain packages, internal/check, internal/norm, internal/eval/eval.go and adapt.go, cmd/eval)
is not generated.
"""

import json

from tools.codegen import model, names

UNIT = "packages/go/brasilinterface"
OUT = f"{UNIT}/internal/eval/generated.go"
SCALARS = {"string": "string", "bool": "bool"}


def core_path() -> str:
    """Return the Go module path of the core package, as spec/conventions/naming.json names it."""
    spec = json.loads((model.ROOT / "spec/conventions/naming.json").read_text())
    return spec["languages"]["go"]["package"]["core"]


def pkg(d: model.Domain) -> str:
    """Return the Go package name of a domain."""
    return names.lower(d.id)


def option_type(d: model.Domain, f: model.Function) -> str:
    """Return the Go type of a function's functional-option type."""
    return f"{pkg(d)}.{names.pascal(f.op)}Option"


def fallible(f: model.Function) -> bool:
    """Return whether the Go call returns an error.

    A predicate returns plain bool unless it takes a free-form argument or option, such as a UF (C-SIG-1, DEC-70);
    a closed enum cannot be misspelt in Go.
    """
    if f.kind != "predicate":
        return bool(f.errors)
    return len(f.params) > 1 or any(o.type != "bool" and not o.enum_values for o in f.options)


def result_type(d: model.Domain, f: model.Function) -> str:
    """Return the Go result type of a function, with an error when the call can fail."""
    t = f.returns
    if t.startswith("record<"):
        # CpfInfo -> Info: the domain prefix is dropped, the package name already says it.
        go = f"{pkg(d)}.{t[7:-1].removeprefix(names.pascal(d.id))}"
    elif t in SCALARS:
        go = SCALARS[t]
    else:
        msg = f"go backend: no Go type for {t} in {d.id}"
        raise SystemExit(msg)
    return f"({go}, error)" if fallible(f) else go


def param_type(p: model.Param) -> str:
    """Return the Go type of a parameter."""
    if p["type"] not in SCALARS:
        msg = f"go backend: no Go type for {p['type']}"
        raise SystemExit(msg)
    return SCALARS[p["type"]]


def pin(d: model.Domain, f: model.Function) -> tuple[str, str]:
    """Return the pinned signature of a function and the native function it must equal."""
    params = [param_type(p) for p in f.params]
    if f.options:
        params.append(f"...{option_type(d, f)}")
    sig = f"func({', '.join(params)}) {result_type(d, f)}"
    return sig, f"{pkg(d)}.{names.pascal(f.op)}"


def pin_block(domains: list[model.Domain]) -> list[str]:
    """Return one var block of pins, columns aligned the way gofmt aligns it."""
    rows = [pin(d, f) for d in domains for f in d.functions]
    width = max(len(sig) for sig, _ in rows)
    return ["var (", *[f"_ {sig.ljust(width)} = {val}" for sig, val in rows], ")"]


def option_call(d: model.Domain, opt: model.Option) -> list[str]:
    """Return the lines of the call that reads one option; an enum gets one map entry per line."""
    key = opt.name
    with_fn = f"{pkg(d)}.With{names.pascal(key)}"
    if opt.type == "bool":
        return [f'boolOpts(o, "{key}", {with_fn})']
    if opt.enum_values:
        typ = f"{pkg(d)}.{names.pascal(key)}"
        keys = [f'"{v}":' for v in opt.enum_values]
        width = max(len(k) for k in keys)
        pairs = [f"{k.ljust(width)} {typ}{names.pascal(v)}," for k, v in zip(keys, opt.enum_values, strict=True)]
        return [f'enumOpts(o, "{key}", map[string]{typ}{{', *pairs, f"}}, {with_fn})"]
    msg = f"go backend: no option mapping for {opt.type} ({key})"
    raise SystemExit(msg)


def option_lines(d: model.Domain, opt: model.Option) -> list[str]:
    """Return the statements that read one option into opts and return on its error."""
    call = option_call(d, opt)
    return ["opts, err := " + call[0], *call[1:], "if err != nil {", "return nil, err", "}"]


def adapter(d: model.Domain, f: model.Function) -> list[str]:
    """Return one registry entry. argString reads one argument, so a function that needs more fails the build here."""
    if len(f.params) > 1 or len(f.options) > 1:
        msg = f"go backend: {f.id} needs more than one argument or option; the adapter takes one of each"
        raise SystemExit(msg)
    a = "a" if f.params else "_"
    o = "o" if f.options else "_"
    out = [f'"{f.id}": func({a} []any, {o} map[string]any) (any, error) {{']
    args: list[str] = []
    if f.params:
        out += ["v0, err := argString(a)", "if err != nil {", "return nil, err", "}"]
        args.append("v0")
    if f.options:
        out += option_lines(d, f.options[0])
        args.append("opts...")
    call = f"{pkg(d)}.{names.pascal(f.op)}({', '.join(args)})"
    out.append(f"return {call}" if fallible(f) else f"return {call}, nil")
    out.append("},")
    return out


def registry(domains: list[model.Domain]) -> list[str]:
    """Return the registry var: one adapter per function, in domain order."""
    body = ["var registry = map[string]entry{"]
    for d in domains:
        for f in d.functions:
            body += adapter(d, f)
    return [*body, "}"]


def indent(lines: list[str]) -> list[str]:
    """Return the lines in gofmt layout by brace depth: a line closing a block starts one level out."""
    out: list[str] = []
    depth = 0
    for line in lines:
        s = line.strip()
        if s.startswith(("}", ")")):
            depth -= 1
        out.append("\t" * depth + s if s else "")
        if s.endswith(("{", "(")):
            depth += 1
    return out


def go_value(v: str | list[str]) -> str:
    """Return a table value as a Go literal: a quoted string, or a brace list of quoted strings."""
    if isinstance(v, str):
        return json.dumps(v)
    return "{" + ", ".join(json.dumps(x) for x in v) + "}"


def data_file(d: model.Domain, tables: dict[str, model.DataTable]) -> str:
    """Return <domain>/data_generated.go: each contract data table as an unexported map."""
    lines = [f"// {model.HEADER}", "", f"package {pkg(d)}", ""]
    for key, block in tables.items():
        vals = block["values"]
        elem = "[]string" if any(isinstance(v, list) for v in vals.values()) else "string"
        width = max(len(json.dumps(k)) for k in vals) + 1
        lines += [f"// Data for {block['rule']}.", f"var {names.camel(key)} = map[string]{elem}{{"]
        lines += [f"\t{(json.dumps(k) + ':').ljust(width)} {go_value(v)}," for k, v in vals.items()]
        lines += ["}", ""]
    return "\n".join(lines[:-1]) + "\n"


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Return the Go files this backend writes, by repo-relative path."""
    files: dict[str, str] = {}
    for d in domains:
        tables = d.contract.get("data")
        if tables is not None:
            files[f"{UNIT}/{pkg(d)}/data_generated.go"] = data_file(d, tables)
    imports = sorted(f'"{core_path()}/{pkg(d)}"' for d in domains)
    lines = [
        f"// {model.HEADER}",
        "",
        "package eval",
        "",
        "import (",
        *[f"\t{p}" for p in imports],
        ")",
        "",
        *registry(domains),
        "",
        "// Signature pins: each fails to build when a public function drifts from the spec.",
        *pin_block(domains),
        "",
    ]
    return {OUT: "\n".join(indent(lines)), **files}
