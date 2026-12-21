"""PHP backend: eval dispatch, signature pins and contract data for packages/php (conventions C-NAME-1, C-SIG).

Writes packages/php/src/Generated/Registry.php (function id -> named-argument call with JSON adapters),
Pins.php (every public signature, checked by PHPStan at level max) and <Domain>Data.php for every
contract data table. Hand-written domain code is not generated.
"""

from typing import cast

from tools.codegen import model, names

OUT = "packages/php/src/Generated"
NS = "BrasilInterface"
SCALARS = frozenset({"string", "bool"})

# Registry helpers that read one option: the PHP type, and the end of the invalid_argument message.
HELPERS = {"flag": ("bool", "must be true or false"), "text": ("string", "must be a string")}

# An absent option takes its default; a present one (even null) must have the declared type.
OPTION_READ = ["        $value = array_key_exists($name, $options) ? $options[$name] : $default;", ""]


def cls(d: model.Domain) -> str:
    """Return the PHP class name of a domain."""
    return names.pascal(d.id)


def helper(o: model.Option) -> str:
    """Return the Registry helper that reads an option: text for an enum, flag for a bool."""
    return "text" if o.enum_values else "flag"


def lit(v: object) -> str:
    """Return the PHP literal of a bool, a string or a list of those (contract data tables)."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str) and "'" not in v and "\\" not in v:
        return f"'{v}'"
    if isinstance(v, list):
        items = cast("list[object]", v)
        return "[" + ", ".join(lit(x) for x in items) + "]"
    msg = f"php backend: unsupported value {v!r}"
    raise SystemExit(msg)


def ret_type(t: str) -> str:
    """Return the PHP type of a return type: a scalar, or a record class of the package."""
    if t in SCALARS:
        return t
    if t.startswith("record<"):
        return f"\\{NS}\\{t[7:-1]}"
    msg = f"php backend: no PHP type for {t}"
    raise SystemExit(msg)


def call(d: model.Domain, f: model.Function) -> str:
    """Return the call of one match arm: positional arguments, then the options by name."""
    args = [f"$args[{i}]" for i in range(len(f.params))]
    args += [f"{o.name}: self::{helper(o)}('{f.id}', $options, '{o.name}', {lit(o.default)})" for o in f.options]
    return f"{cls(d)}::{f.op}({', '.join(args)})"


def helper_lines(name: str) -> list[str]:
    """Return one Registry helper: the option when it has the type, else invalid_argument."""
    typ, want = HELPERS[name]
    return [
        "    /** @param array<mixed> $options */",
        f"    private static function {name}(string $fn, array $options, string $name, {typ} $default): {typ}",
        "    {",
        *OPTION_READ,
        f"        if (is_{typ}($value)) {{",
        "            return $value;",
        "        }",
        "",
        (
            "        throw new \\BrasilInterface\\BrasilInterfaceException("
            f'\\BrasilInterface\\ErrorKind::InvalidArgument, $fn, "{{$fn}}: {{$name}} {want}");'
        ),
        "    }",
        "",
    ]


def helpers(domains: list[model.Domain]) -> list[str]:
    """Return the Registry helpers that the options of these domains use."""
    used = {helper(o) for d in domains for f in d.functions for o in f.options}
    return [line for name in HELPERS if name in used for line in helper_lines(name)]


def registry(domains: list[model.Domain]) -> str:
    """Return Registry.php: the conformance dispatch, one match arm per function."""
    uses = [f"use {NS}\\{cls(d)};" for d in domains]
    arms = [f"            '{f.id}' => {call(d, f)}," for d in domains for f in d.functions]
    lines = [
        "<?php",
        "",
        f"// {model.HEADER}",
        "",
        "declare(strict_types=1);",
        "",
        f"namespace {NS}\\Generated;",
        "",
        *uses,
        "",
        "final class Registry",
        "{",
        "    /**",
        "     * @param array<mixed> $args",
        "     * @param array<mixed> $options",
        "     */",
        "    public static function call(string $fn, array $args, array $options): mixed",
        "    {",
        "        return match ($fn) {",
        *arms,
        '            default => throw new \\LogicException("unknown function: {$fn}"),',
        "        };",
        "    }",
        "",
        *helpers(domains),
    ]
    while lines[-1] == "":
        lines.pop()
    return "\n".join([*lines, "}", ""])


def pin_var(d: model.Domain, f: model.Function) -> str:
    """Return the PHP variable that holds the pinned closure of one function."""
    return f"{d.id}{names.pascal(f.op)}"


def pin(d: model.Domain, f: model.Function) -> list[str]:
    """Return the typed assignment that pins one public signature."""
    params = ["mixed"] * len(f.params)
    params += [f"\\{NS}\\{names.pascal(o.name)}|string=" if o.enum_values else "bool=" for o in f.options]
    var = pin_var(d, f)
    return [
        f"        /** @var \\Closure({', '.join(params)}): {ret_type(f.returns)} ${var} */",
        f"        ${var} = {cls(d)}::{f.op}(...);",
    ]


def pins(domains: list[model.Domain]) -> str:
    """Return Pins.php: one typed closure per public signature, all returned by check()."""
    uses = [f"use {NS}\\{cls(d)};" for d in domains]
    body = [line for d in domains for f in d.functions for line in pin(d, f)]
    returned = [f"            ${pin_var(d, f)}," for d in domains for f in d.functions]
    lines = [
        "<?php",
        "",
        f"// {model.HEADER}",
        "",
        "declare(strict_types=1);",
        "",
        f"namespace {NS}\\Generated;",
        "",
        *uses,
        "",
        "/** Signature pins: PHPStan (level max) checks each closure type against its method. Tests call check(). */",
        "final class Pins",
        "{",
        "    /** @return list<\\Closure> */",
        "    public static function check(): array",
        "    {",
        *body,
        "        return [",
        *returned,
        "        ];",
        "    }",
        "}",
        "",
    ]
    return "\n".join(lines)


def data_file(d: model.Domain, tables: dict[str, model.DataTable]) -> str:
    """Return <Domain>Data.php: one public constant per contract data table."""
    consts: list[str] = []
    for name, table in tables.items():
        consts += [f"    public const {names.upper_snake(name)} = ["]
        consts += [f"        {lit(k)} => {lit(v)}," for k, v in table["values"].items()]
        consts += ["    ];", ""]
    lines = [
        "<?php",
        "",
        f"// {model.HEADER}",
        "",
        "declare(strict_types=1);",
        "",
        f"namespace {NS}\\Generated;",
        "",
        f"final class {cls(d)}Data",
        "{",
        *consts[:-1],
        "}",
        "",
    ]
    return "\n".join(lines)


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Return every generated PHP file of the package, by repo path."""
    out = {
        f"{OUT}/Registry.php": registry(domains),
        f"{OUT}/Pins.php": pins(domains),
    }
    for d in domains:
        tables = d.contract.get("data", {})
        if tables:
            out[f"{OUT}/{cls(d)}Data.php"] = data_file(d, tables)
    return out
