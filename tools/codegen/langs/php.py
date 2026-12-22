"""PHP backend: eval dispatch, signature pins and contract data for packages/php (conventions C-NAME-1, C-SIG).

Writes, for both Composer packages, src/Generated/Registry.php (function id -> named-argument call with
JSON adapters) and Pins.php (every public signature, checked by PHPStan at level max), and <Domain>Data.php
for the tables of every contract. Hand-written domain code is not generated.
"""

from dataclasses import dataclass
from typing import cast

from tools.codegen import model, names


@dataclass(frozen=True)
class Package:
    """Where a package keeps its generated files, its namespace, and its error types."""

    out: str
    ns: str
    error: str


PACKAGES = {
    "core": Package("packages/php/src/Generated", "BrasilInterface", "BrasilInterfaceException"),
    "apis": Package("packages/php/apis/src/Generated", "BrasilInterface\\Apis", "BrasilInterfaceApiException"),
}
SCALARS = {"string": "string", "bool": "bool", "decimal": "string", "date": "string", "uf": "string", "int": "int"}

# Registry helpers that read one option or record field: the PHP type, the test, and the end of the error message.
HELPERS = {
    "flag": ("bool", "is_bool($value)", "must be true or false"),
    "text": ("string", "is_string($value)", "must be a string"),
    "optionalText": ("?string", "$value === null || is_string($value)", "must be a string"),
    "seconds": ("int|float", "is_int($value) || is_float($value)", "must be a number of seconds"),
}


def cls(d: model.Domain) -> str:
    """Return the PHP class name of a domain."""
    return names.module("php", d.id)


def helper(o: model.Option) -> str:
    """Return the Registry helper that reads an option."""
    if o.type == "bool":
        return "flag"
    if o.type == "int":
        return "seconds"
    return "text" if o.enum_values else "optionalText"


def default(o: model.Option) -> object:
    """Return the default of an option. A text the contract has no value for, or the client fills in, is null."""
    return None if helper(o) == "optionalText" else o.default


def lit(v: object) -> str:
    """Return the PHP literal of a scalar, or of a list of those (contract data tables)."""
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, str):
        escaped = v.replace("\\", "\\\\").replace("'", "\\'")
        return f"'{escaped}'"
    return "[" + ", ".join(lit(x) for x in cast("list[object]", v)) + "]"


def php_type(p: Package, t: str) -> str:
    """Return the PHP type of a result, as PHPStan reads it."""
    if t in SCALARS:
        return SCALARS[t]
    item = model.inner(t, "list")
    if item is not None:
        return f"list<{php_type(p, item)}>"
    item = model.inner(t, "optional")
    if item is not None:
        return f"{php_type(p, item)}|null"
    name = model.record_name(t)
    if name is None:
        msg = f"php backend: no PHP type for {t}"
        raise SystemExit(msg)
    return f"\\{p.ns}\\{name}"


def option(p: Package, fn: str, o: model.Option) -> str:
    """Return one option by name. The text of an enum option becomes its case; no case is invalid_argument (C-OPT-2)."""
    read = f"self::{helper(o)}('{fn}', $options, '{o.name}', {lit(default(o))})"
    if not o.enum_values:
        return f"{o.name}: {read}"
    case = f"\\{p.ns}\\{names.pascal(o.name)}::tryFrom({read})"
    error = f"\\{p.ns}\\BrasilInterfaceException::badArgument"
    bad = f"{error}('{fn}', '{o.name}', 'C-OPT-2', '{o.name} is not a known value')"
    return f"{o.name}: {case} ?? throw {bad}"


def call(p: Package, d: model.Domain, f: model.Function) -> str:
    """Return the call of one match arm: positional arguments, then the options by name."""
    args: list[str] = []
    for i, param in enumerate(f.params):
        record = model.record_name(param["type"])
        if record is not None:
            args.append(f"self::{names.camel(record)}('{f.id}', '{param['name']}', $args[{i}])")
        elif param["type"] in TEXT_TYPES:
            args.append(f"self::argText('{f.id}', '{param['name']}', $args[{i}])")
        else:
            args.append(f"$args[{i}]")
    args += [option(p, f.id, o) for o in f.options]
    return f"{cls(d)}::{f.op}({', '.join(args)})"


def helper_lines(p: Package, name: str) -> list[str]:
    """Return one Registry helper: the value when it has the type, its default when absent, else invalid_argument."""
    typ, test, want = HELPERS[name]
    return [
        "    /** @param array<mixed> $given */",
        f"    private static function {name}(string $fn, array $given, string $name, {typ} $default): {typ}",
        "    {",
        "        $value = array_key_exists($name, $given) ? $given[$name] : $default;",
        "",
        f"        if ({test}) {{",
        "            return $value;",
        "        }",
        "",
        f'        throw \\{p.ns}\\{p.error}::badArgument($fn, $name, "C-OPT-2", "{{$name}} {want}");',
        "    }",
        "",
    ]


def field_helper(t: str) -> str:
    """Return the Registry helper that reads a field of a record argument."""
    return "text" if model.inner(t, "optional") is None else "optionalText"


def record_lines(p: Package, d: model.Domain, record: str) -> list[str]:
    """Return the Registry function that builds a record argument from its JSON object, refusing an undeclared key."""
    rows: list[str] = []
    for name, t in d.types[record].items():
        kind = field_helper(t)
        rows.append(
            f"            {name}: self::{kind}($fn, $given, '{name}', {'null' if kind != 'text' else lit('')}),"
        )
    return [
        f"    private static function {names.camel(record)}(string $fn, string $arg, mixed $json): \\{p.ns}\\{record}",
        "    {",
        "        if (!$json instanceof \\stdClass) {",
        f'            throw \\{p.ns}\\{p.error}::badArgument($fn, $arg, "C-OPT-1", "{{$arg}} must be an object");',
        "        }",
        "        $given = get_object_vars($json);",
        f"        $unknown = array_diff_key($given, array_flip({lit(sorted(d.types[record]))}));",
        "        if ($unknown !== []) {",
        "            $key = (string) array_key_first($unknown);",
        f'            throw \\{p.ns}\\{p.error}::badArgument($fn, $key, "C-OPT-1", "unknown field {{$key}}");',
        "        }",
        "",
        f"        return new \\{p.ns}\\{record}(",
        *rows,
        "        );",
        "    }",
        "",
    ]


# The Registry helper that types a text argument as a string (C-NORM-1): another type is a TypeError.
ARG_TEXT = [
    "    /** A text argument, which the function takes as a string (C-NORM-1). Another type is a TypeError. */",
    "    private static function argText(string $fn, string $name, mixed $value): string",
    "    {",
    "        if (\\is_string($value)) {",
    "            return $value;",
    "        }",
    "",
    '        throw new \\TypeError("{$fn}: {$name} must be a string");',
    "    }",
    "",
]


def helpers(p: Package, domains: list[model.Domain]) -> list[str]:
    """Return the Registry functions that the arguments and options of these domains use."""
    used = {helper(o) for d in domains for f in d.functions for o in f.options}
    out: list[str] = []
    if any(x["type"] in TEXT_TYPES for d in domains for f in d.functions for x in f.params):
        out += ARG_TEXT
    for d in domains:
        for record in model.records_in(d, [x["type"] for f in d.functions for x in f.params]):
            used |= {field_helper(t) for t in d.types[record].values()}
            out += record_lines(p, d, record)
    return out + [line for name in HELPERS if name in used for line in helper_lines(p, name)]


def file(p: Package, body: list[str]) -> str:
    """Return a PHP file of the package's Generated namespace."""
    head = ["<?php", "", f"// {model.HEADER}", "", "declare(strict_types=1);", "", f"namespace {p.ns}\\Generated;", ""]
    while body[-1] == "":
        body.pop()
    return "\n".join([*head, *body, "}", ""])


def options_lines(domains: list[model.Domain]) -> list[str]:
    """Return the table of the option names each function declares, sorted by function id (C-OPT-1)."""
    funcs = sorted((f for d in domains for f in d.functions), key=lambda f: f.id)
    return [
        "    /** The option names each function declares. The JSON boundary refuses any other key (C-OPT-1). */",
        "    public const OPTIONS = [",
        *(f"        {lit(f.id)} => {lit(sorted(o.name for o in f.options))}," for f in funcs),
        "    ];",
        "",
        "    /** @return list<string> */",
        "    public static function options(string $fn): array",
        "    {",
        '        return self::OPTIONS[$fn] ?? throw new \\LogicException("unknown function: {$fn}");',
        "    }",
        "",
    ]


def registry(p: Package, domains: list[model.Domain]) -> str:
    """Return Registry.php: the conformance dispatch, one match arm per function, and the declared options."""
    return file(
        p,
        [
            *(f"use {p.ns}\\{cls(d)};" for d in domains),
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
            *(f"            '{f.id}' => {call(p, d, f)}," for d in domains for f in d.functions),
            '            default => throw new \\LogicException("unknown function: {$fn}"),',
            "        };",
            "    }",
            "",
            *options_lines(domains),
            *helpers(p, domains),
        ],
    )


# Spec types PHP takes as `string` (C-NORM-1, C-NORM-9): identifiers, dates, UFs and decimal strings.
TEXT_TYPES = frozenset({"string", "date", "uf", "decimal"})


def pin_var(d: model.Domain, f: model.Function) -> str:
    """Return the PHP variable that holds the pinned closure of one function."""
    return f"{d.id}{names.pascal(f.op)}"


def pin(p: Package, d: model.Domain, f: model.Function) -> list[str]:
    """Return the typed assignment that pins one public signature. Text is string (C-NORM-1); an integer is mixed."""
    params: list[str] = []
    for param in f.params:
        record = model.record_name(param["type"])
        if record is not None:
            params.append(f"\\{p.ns}\\{record}")
        else:
            params.append("string" if param["type"] in TEXT_TYPES else "mixed")
    for o in f.options:
        typ = f"\\{p.ns}\\{names.pascal(o.name)}" if o.enum_values else HELPERS[helper(o)][0]
        params.append(f"{typ}=")
    var = pin_var(d, f)
    return [
        f"        /** @var \\Closure({', '.join(params)}): ({php_type(p, f.returns)}) ${var} */",
        f"        ${var} = {cls(d)}::{f.op}(...);",
    ]


def pins(p: Package, domains: list[model.Domain]) -> str:
    """Return Pins.php: one typed closure per public signature, all returned by check()."""
    return file(
        p,
        [
            *(f"use {p.ns}\\{cls(d)};" for d in domains),
            "",
            "/** Signature pins: PHPStan (level max) checks each closure against its method. Tests call check(). */",
            "final class Pins",
            "{",
            "    /** @return list<\\Closure> */",
            "    public static function check(): array",
            "    {",
            *(line for d in domains for f in d.functions for line in pin(p, d, f)),
            "        return [",
            *(f"            ${pin_var(d, f)}," for d in domains for f in d.functions),
            "        ];",
            "    }",
        ],
    )


def table_lines(name: str, table: model.KeyTable | model.RowTable) -> list[str]:
    """Return one contract data table as a public constant. An absent cell of a row is null."""
    if isinstance(table, model.KeyTable):
        doc = f"    /** {table.rule} */"
        rows = [f"        {lit(k)} => {lit(v)}," for k, v in table.values.items()]
    else:
        cells = ", ".join(
            f"{'string|null' if any(r[i] is None for r in table.rows) else 'string'}" for i in range(len(table.columns))
        )
        doc = f"    /** {table.rule}: {', '.join(table.columns)}. @var list<array{{{cells}}}> */"
        rows = [f"        {lit(r)}," for r in table.rows]
    return [doc, f"    public const {names.upper_snake(name)} = [", *rows, "    ];", ""]


def data_file(p: Package, d: model.Domain) -> str:
    """Return <Domain>Data.php: one public constant per contract data table. Only its own domain loads it."""
    consts = [line for name, table in d.tables.items() for line in table_lines(name, table)]
    return file(p, [f"final class {cls(d)}Data", "{", *consts])


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Return every generated PHP file of both packages, by repo path."""
    out: dict[str, str] = {}
    for package, p in PACKAGES.items():
        own = [d for d in domains if d.package == package]
        out[f"{p.out}/Registry.php"] = registry(p, own)
        out[f"{p.out}/Pins.php"] = pins(p, own)
        out.update({f"{p.out}/{cls(d)}Data.php": data_file(p, d) for d in own if d.tables})
    return out
