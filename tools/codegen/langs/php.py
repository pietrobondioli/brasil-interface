"""PHP backend: eval dispatch, signature pins and contract data for packages/php (conventions C-NAME-1, C-SIG).

Writes packages/php/src/Generated/Registry.php (function id -> named-argument call with JSON adapters),
Pins.php (every public signature, checked by PHPStan at level max) and <Domain>Data.php for every
contract data table. Hand-written domain code is not generated.
"""

from tools.codegen import model, names

OUT = "packages/php/src/Generated"
NS = "BrasilInterface"
SCALARS = {"string": "string", "bool": "bool"}


def cls(d: model.Domain) -> str:
    return names.pascal(d.id)


def helper(o: model.Option) -> str:
    return "text" if o.enum_values else "flag"


def lit(v: object) -> str:
    """PHP literal for a bool, a string or a list of those (contract data tables)."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str) and "'" not in v and "\\" not in v:
        return f"'{v}'"
    if isinstance(v, list):
        return "[" + ", ".join(lit(x) for x in v) + "]"
    raise SystemExit(f"php backend: unsupported value {v!r}")


def ret_type(t: str, full: bool) -> str:
    if t in SCALARS:
        return SCALARS[t]
    if t.startswith("record<"):
        return f"\\{NS}\\{t[7:-1]}" if full else t[7:-1]
    raise SystemExit(f"php backend: no PHP type for {t}")


def call(d: model.Domain, f: model.Function) -> str:
    args = [f"$args[{i}]" for i in range(len(f.params))]
    args += [f"{o.name}: self::{helper(o)}('{f.id}', $options, '{o.name}', {lit(o.default)})" for o in f.options]
    return f"{cls(d)}::{f.op}({', '.join(args)})"


# An absent option takes its default; a present one (even null) must have the declared type.
OPTION_READ = ["        $value = array_key_exists($name, $options) ? $options[$name] : $default;", ""]


def helpers(domains: list[model.Domain]) -> list[str]:
    used = {helper(o) for d in domains for f in d.functions for o in f.options}
    out = []
    if "flag" in used:
        out += [
            "    /** @param array<mixed> $options */",
            "    private static function flag(string $fn, array $options, string $name, bool $default): bool",
            "    {",
            *OPTION_READ,
            "        if (is_bool($value)) {",
            "            return $value;",
            "        }",
            "",
            "        throw new \\BrasilInterface\\BrasilInterfaceException(\\BrasilInterface\\ErrorKind::InvalidArgument, $fn, \"{$fn}: {$name} must be true or false\");",
            "    }",
            "",
        ]
    if "text" in used:
        out += [
            "    /** @param array<mixed> $options */",
            "    private static function text(string $fn, array $options, string $name, string $default): string",
            "    {",
            *OPTION_READ,
            "        if (is_string($value)) {",
            "            return $value;",
            "        }",
            "",
            "        throw new \\BrasilInterface\\BrasilInterfaceException(\\BrasilInterface\\ErrorKind::InvalidArgument, $fn, \"{$fn}: {$name} must be a string\");",
            "    }",
            "",
        ]
    return out


def registry(domains: list[model.Domain]) -> str:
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
        "            default => throw new \\LogicException(\"unknown function: {$fn}\"),",
        "        };",
        "    }",
        "",
        *helpers(domains),
    ]
    while lines[-1] == "":
        lines.pop()
    return "\n".join([*lines, "}", ""])


def pin(d: model.Domain, f: model.Function) -> list[str]:
    params = ["mixed"] * len(f.params)
    params += [
        ("bool=" if not o.enum_values else f"\\{NS}\\{names.pascal(o.name)}|string=") for o in f.options
    ]
    var = f"{d.id}{names.pascal(f.op)}"
    return [
        f"        /** @var \\Closure({', '.join(params)}): {ret_type(f.returns, True)} ${var} */",
        f"        ${var} = {cls(d)}::{f.op}(...);",
    ]


def pins(domains: list[model.Domain]) -> str:
    uses = [f"use {NS}\\{cls(d)};" for d in domains]
    body = [line for d in domains for f in d.functions for line in pin(d, f)]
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
        "/** Signature pins: PHPStan (level max) checks each closure type against its method. Never called. */",
        "final class Pins",
        "{",
        "    public static function check(): void",
        "    {",
        *body,
        "    }",
        "}",
        "",
    ]
    return "\n".join(lines)


def data_file(d: model.Domain, tables: dict) -> str:
    consts: list[str] = []
    for name, table in tables.items():
        values = table["values"]
        if not isinstance(values, dict):
            raise SystemExit(f"php backend: data table {d.id}.{name} is not a map")
        consts += [f"    public const {names.upper_snake(name)} = ["]
        consts += [f"        {lit(k)} => {lit(v)}," for k, v in values.items()]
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
    out = {
        f"{OUT}/Registry.php": registry(domains),
        f"{OUT}/Pins.php": pins(domains),
    }
    for d in domains:
        tables = d.contract.get("data", {})
        if tables:
            out[f"{OUT}/{cls(d)}Data.php"] = data_file(d, tables)
    return out
