"""Go backend: eval dispatch, signature pins and data tables for both Go modules (conventions C-NAME-1, C-SIG).

Writes internal/eval/generated.go in packages/go/brasilinterface and packages/go/brasilinterface-apis: the
function id -> native call registry with JSON adapters, and one compile-time pin per public function, so a
signature that drifts from the spec does not build. Each contract table is <domain>/data_generated.go.
Hand-written code (domain packages, internal/, except that file, and cmd/eval) is not generated.
"""

import json

from tools.codegen import model, names

UNIT = "packages/go"
SCALARS = {"string": "string", "bool": "bool", "decimal": "string", "date": "string", "uf": "string", "int": "int64"}
# The adapter that reads an argument of each Go type.
READERS = {"string": "argString", "int64": "argInt"}


def module_path(package: str) -> str:
    """Return the Go module path of a package, as spec/conventions/naming.json names it."""
    spec = json.loads((model.ROOT / "spec/conventions/naming.json").read_text())
    return spec["languages"]["go"]["package"][package]


def folder(package: str) -> str:
    """Return the folder of a package: the last element of its module path."""
    return f"{UNIT}/{module_path(package).rsplit('/', 1)[1]}"


def pkg(d: model.Domain) -> str:
    """Return the Go package name of a domain."""
    return names.lower(d.id)


def option_type(d: model.Domain, f: model.Function) -> str:
    """Return the functional-option type of a function. All clients share one, in the root package (C-NET-5)."""
    return "apis.Option" if d.package == "apis" else f"{pkg(d)}.{names.pascal(f.op)}Option"


def go_type(d: model.Domain, t: str) -> str:
    """Return the Go type of a contract type, optional ones aside."""
    if t in SCALARS:
        return SCALARS[t]
    item = model.inner(t, "list")
    if item is not None:
        return f"[]{go_type(d, item)}"
    name = model.record_name(t)
    if name is None:
        msg = f"go backend: no Go type for {t} in {d.id}"
        raise SystemExit(msg)
    # CpfInfo -> Info: the domain prefix is dropped, the package name already says it (C-NAME-1).
    return f"{pkg(d)}.{name.removeprefix(names.pascal(d.id))}"


def result_types(d: model.Domain, f: model.Function) -> list[str]:
    """Return the Go results: none is a nil pointer when the call can also fail, else a false bool (C-ERR-5)."""
    item = model.inner(f.returns, "optional")
    if item is None:
        return [go_type(d, f.returns), *(["error"] if f.can_fail else [])]
    go = go_type(d, item)
    return [f"*{go}", "error"] if f.can_fail else [go, "bool"]


def pin(d: model.Domain, f: model.Function) -> tuple[str, str]:
    """Return the pinned signature of a function and the native function it must equal."""
    params = ["context.Context"] if d.package == "apis" else []
    params += [go_type(d, p["type"]) for p in f.params]
    if f.options:
        params.append(f"...{option_type(d, f)}")
    results = result_types(d, f)
    ret = results[0] if len(results) == 1 else f"({', '.join(results)})"
    return f"func({', '.join(params)}) {ret}", f"{pkg(d)}.{names.pascal(f.op)}"


def pin_block(domains: list[model.Domain]) -> list[str]:
    """Return one var block of pins, columns aligned the way gofmt aligns it."""
    rows = [pin(d, f) for d in domains for f in d.functions]
    width = max(len(sig) for sig, _ in rows)
    return ["var (", *[f"_ {sig.ljust(width)} = {val}" for sig, val in rows], ")"]


def with_name(d: model.Domain, f: model.Function, o: model.Option) -> str:
    """Return the constructor of an option. Two functions that share its name each get their own (naming.json)."""
    shared = sum(any(x.name == o.name for x in g.options) for g in d.functions) > 1
    return f"{pkg(d)}.{names.pascal(f.op) if shared else ''}With{names.pascal(o.name)}"


def option_lines(d: model.Domain, f: model.Function) -> list[str]:
    """Return the statements that read the options into opts and return on an error."""
    fail = ["if err != nil {", "return nil, err", "}"]
    if d.package == "apis":
        return ["opts, err := clientOpts(o)", *fail]
    if len(f.options) > 1:
        msg = f"go backend: {f.id} has more than one option; the adapter reads one"
        raise SystemExit(msg)
    opt = f.options[0]
    make = with_name(d, f, opt)
    if opt.type == "bool":
        return [f'opts, err := boolOpts(o, "{opt.name}", {make})', *fail]
    if not opt.enum_values:
        return [f'opts, err := stringOpts(o, "{opt.name}", {make})', *fail]
    typ = f"{pkg(d)}.{names.pascal(opt.name)}"
    keys = [f'"{v}":' for v in opt.enum_values]
    width = max(len(k) for k in keys)
    pairs = [f"{k.ljust(width)} {typ}{names.pascal(v)}," for k, v in zip(keys, opt.enum_values, strict=True)]
    return [f'opts, err := enumOpts(o, "{opt.name}", map[string]{typ}{{', *pairs, f"}}, {make})", *fail]


def adapter(d: model.Domain, f: model.Function) -> list[str]:
    """Return one registry entry: read each argument, read the options, call."""
    out = [f'"{f.id}": func({"a" if f.params else "_"} []any, {"o" if f.options else "_"} map[string]any) (any, error) {{']
    args = ["context.Background()"] if d.package == "apis" else []
    for i, p in enumerate(f.params):
        go = go_type(d, p["type"])
        out += [f"v{i}, err := {READERS.get(go, f'argRecord[{go}]')}(a, {i})", "if err != nil {", "return nil, err", "}"]
        args.append(f"v{i}")
    if f.options:
        out += option_lines(d, f)
        args.append("opts...")
    call = f"{pkg(d)}.{names.pascal(f.op)}({', '.join(args)})"
    results = result_types(d, f)
    if results[-1] == "bool" and len(results) > 1:
        out += [f"v, ok := {call}", "if !ok {", "return nil, nil", "}", "return v, nil"]
    else:
        out.append(f"return {call}" if f.can_fail else f"return {call}, nil")
    return [*out, "},"]


def registry(domains: list[model.Domain]) -> list[str]:
    """Return the registry var: one adapter per function, in domain order."""
    body = [line for d in domains for f in d.functions for line in adapter(d, f)]
    return ["var registry = map[string]entry{", *body, "}"]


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


def go_value(v: object) -> str:
    """Return a table value as a Go literal: a quoted string, or a brace list. An absent cell is empty."""
    if isinstance(v, list):
        return "{" + ", ".join(go_value(x) for x in v) + "}"
    return '""' if v is None else json.dumps(v, ensure_ascii=False)


def table_lines(key: str, table: model.KeyTable | model.RowTable) -> list[str]:
    """Return one contract table as an unexported var: a map by key, or a slice of `<key>Row`."""
    var = names.camel(key)
    if isinstance(table, model.KeyTable):
        elem = "[]string" if any(isinstance(v, list) for v in table.values.values()) else "string"
        width = max(len(json.dumps(k)) for k in table.values) + 1
        rows = [f"\t{(json.dumps(k) + ':').ljust(width)} {go_value(v)}," for k, v in table.values.items()]
        return [f"// Data for {table.rule}.", f"var {var} = map[string]{elem}{{", *rows, "}", ""]
    return [
        f"// {var}Row is one row of {var}. An absent cell is empty.",
        f"type {var}Row struct {{",
        f"\t{', '.join(names.camel(c) for c in table.columns)} string",
        "}",
        "",
        f"// Data for {table.rule}.",
        f"var {var} = []{var}Row{{",
        *(f"\t{go_value(r)}," for r in table.rows),
        "}",
        "",
    ]


def data_file(d: model.Domain) -> str:
    """Return <domain>/data_generated.go: each contract data table as an unexported var."""
    lines = [f"// {model.HEADER}", "", f"package {pkg(d)}", ""]
    lines += [line for key, table in d.tables.items() for line in table_lines(key, table)]
    return "\n".join(lines[:-1]) + "\n"


def eval_file(package: str, domains: list[model.Domain]) -> str:
    """Return generated.go: the registry and the pins of one module."""
    path = module_path(package)
    own = [f'"{path}/{pkg(d)}"' for d in domains]
    std: list[str] = []
    if package == "apis":
        own.append(f'apis "{path}"')
        std = ['\t"context"', ""]
    imports = sorted(own, key=lambda line: line[line.index('"') :])
    lines = [
        f"// {model.HEADER}",
        "",
        "package eval",
        "",
        "import (",
        *std,
        *(f"\t{line}" for line in imports),
        ")",
        "",
        *registry(domains),
        "",
        "// Signature pins: each fails to build when a public function drifts from the spec.",
        *pin_block(domains),
        "",
    ]
    return "\n".join(indent(lines))


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Return the Go files this backend writes, by repo-relative path."""
    out: dict[str, str] = {}
    for package in ("core", "apis"):
        own = [d for d in domains if d.package == package]
        out[f"{folder(package)}/internal/eval/generated.go"] = eval_file(package, own)
        out.update({f"{folder(package)}/{pkg(d)}/data_generated.go": data_file(d) for d in own if d.tables})
    return out
