"""Go backend: eval dispatch and signature pins for packages/go (conventions C-NAME-1, C-SIG).

Writes packages/go/cmd/eval/generated.go: the function id -> native call registry with JSON adapters,
and one compile-time pin per public function, so a signature that drifts from the spec does not build.
Hand-written code (domain packages, internal/, cmd/eval/main.go and adapt.go) is not generated.
"""

import json

import main
import model
import names

OUT = "packages/go/cmd/eval/generated.go"
SCALARS = {"string": "string", "bool": "bool"}


def core_path() -> str:
    spec = json.loads((model.ROOT / "spec/conventions/naming.json").read_text())
    return spec["languages"]["go"]["package"]["core"]


def pkg(d: model.Domain) -> str:
    return names.lower(d.id)


def option_type(d: model.Domain, f: model.Function) -> str:
    return f"{pkg(d)}.{names.pascal(f.op)}Option"


def result_type(d: model.Domain, f: model.Function) -> str:
    t = f.returns
    if t.startswith("record<"):
        # CpfInfo -> Info: the domain prefix is dropped, the package name already says it.
        go = f"{pkg(d)}.{t[7:-1].removeprefix(names.pascal(d.id))}"
    elif t in SCALARS:
        go = SCALARS[t]
    else:
        raise SystemExit(f"go backend: no Go type for {t} in {d.id}")
    return f"({go}, error)" if f.errors else go


def param_type(p: dict) -> str:
    if p["type"] not in SCALARS:
        raise SystemExit(f"go backend: no Go type for {p['type']}")
    return SCALARS[p["type"]]


def pin(d: model.Domain, f: model.Function) -> tuple[str, str]:
    params = [param_type(p) for p in f.params]
    if f.options:
        params.append(f"...{option_type(d, f)}")
    sig = f"func({', '.join(params)}) {result_type(d, f)}"
    return sig, f"{pkg(d)}.{names.pascal(f.op)}"


def pin_block(domains: list[model.Domain]) -> list[str]:
    """One var block, columns aligned the way gofmt aligns it."""
    rows = [pin(d, f) for d in domains for f in d.functions]
    width = max(len(sig) for sig, _ in rows)
    return ["var (", *[f"_ {sig.ljust(width)} = {val}" for sig, val in rows], ")"]


def option_lines(d: model.Domain, f: model.Function, i: int, opt: model.Option) -> list[str]:
    key = opt.name
    with_fn = f"{pkg(d)}.With{names.pascal(key)}"
    if opt.type == "bool":
        call = f'boolOpts(o, "{key}", {with_fn})'
    elif opt.enum_values:
        pairs = ", ".join(
            f'"{v}": {pkg(d)}.{names.pascal(key)}{names.pascal(v)}' for v in opt.enum_values
        )
        values = f"map[string]{pkg(d)}.{names.pascal(key)}{{{pairs}}}"
        call = f'enumOpts(o, "{key}", {values}, {with_fn})'
    else:
        raise SystemExit(f"go backend: no option mapping for {opt.type} ({f.id})")
    return [
        f"x{i}, err := {call}",
        "if err != nil {",
        "return nil, err",
        "}",
        f"opts = append(opts, x{i}...)",
    ]


def adapter(d: model.Domain, f: model.Function) -> list[str]:
    a = "a" if f.params else "_"
    o = "o" if f.options else "_"
    out = [f'"{f.id}": func({a} []any, {o} map[string]any) (any, error) {{']
    args = []
    for i in range(len(f.params)):
        out += [f"v{i}, err := argString(a, {i})", "if err != nil {", "return nil, err", "}"]
        args.append(f"v{i}")
    if f.options:
        out.append(f"var opts []{option_type(d, f)}")
        for i, opt in enumerate(f.options):
            out += option_lines(d, f, i, opt)
        args.append("opts...")
    call = f"{pkg(d)}.{names.pascal(f.op)}({', '.join(args)})"
    out.append(f"return {call}" if f.errors else f"return {call}, nil")
    out.append("},")
    return out


def registry(domains: list[model.Domain]) -> list[str]:
    body = ["var registry = map[string]entry{"]
    for d in domains:
        for f in d.functions:
            body += adapter(d, f)
    return [*body, "}"]


def indent(lines: list[str]) -> list[str]:
    """gofmt layout by brace depth: a line closing a block starts one level out."""
    out, depth = [], 0
    for line in lines:
        s = line.strip()
        if s.startswith(("}", ")")):
            depth -= 1
        out.append("\t" * depth + s if s else "")
        if s.endswith(("{", "(")):
            depth += 1
    return out


def data_file(d: model.Domain) -> str:
    """packages/go/<domain>/data_generated.go: the contract `data` tables as unexported maps."""
    lines = [f"// {main.HEADER}", "", f"package {pkg(d)}", ""]
    for key, block in d.contract["data"].items():
        vals = block["values"]
        width = max(len(json.dumps(k)) for k in vals) + 1
        lines += [f"// {block['rule']}", f"var {names.camel(key)} = map[string]string{{"]
        lines += [f"\t{(json.dumps(k) + ':').ljust(width)} {json.dumps(v)}," for k, v in vals.items()]
        lines += ["}", ""]
    return "\n".join(lines[:-1]) + "\n"


def render(domains: list[model.Domain]) -> dict[str, str]:
    core = core_path()
    files = {f"packages/go/{pkg(d)}/data_generated.go": data_file(d) for d in domains if "data" in d.contract}
    imports = sorted(f'"{core}/{pkg(d)}"' for d in domains)
    lines = [
        f"// {main.HEADER}",
        "",
        "package main",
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
