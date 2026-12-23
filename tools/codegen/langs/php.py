"""PHP backend: eval dispatch, signature pins and contract data for packages/php (conventions C-NAME-1, C-SIG).

Writes, for both Composer packages, one <Domain>Registry.php per domain with functions (a closure per function
id that makes the named-argument call with JSON adapters, the declared options, and the record readers of that
domain) and one <Domain>Pins.php (every public signature of that domain, checked by PHPStan at level max). Registry.php
is the index: it merges the areas and does the one unknown-id lookup. Pins.php joins the pins of the areas.
Readers.php holds the shared readers the package uses. One file per domain keeps two pull requests that add
different domains out of each other's files. Also <Domain>Data.php for the tables of every contract.
Hand-written domain code is not generated.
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
    "uf": ("?string", "$value === null || is_string($value)", "must be a string"),
}
# The rule a wrong value of a helper breaks: a UF is C-NORM-9 (argument or option, DEC-333); the rest is C-OPT-2.
HELPER_RULE = {"uf": "C-NORM-9"}
# The rule of a uf argument that is not text, where the domain has its own.
UF_RULES = {"state": "state.R5"}
# The rule of a record argument and of its fields when they are wrong. A record the spec names breaks its own rule
# (PixCodeInput is R34); the others keep C-OPT-1 for the argument and C-OPT-2 for a field.
RECORD_RULES = {"PixCodeInput": "pixCode.R34"}


def cls(d: model.Domain) -> str:
    """Return the PHP class name of a domain."""
    return names.module("php", d.id)


def registry_class(d: model.Domain) -> str:
    """Return the class name of a domain's registry area."""
    return f"{cls(d)}Registry"


def pins_class(d: model.Domain) -> str:
    """Return the class name of a domain's pins area."""
    return f"{cls(d)}Pins"


def shared(p: Package) -> str:
    """Return the Readers class of the package, which holds the readers every area calls."""
    return f"\\{p.ns}\\Generated\\Readers"


def helper(o: model.Option) -> str:
    """Return the Registry helper that reads an option."""
    if o.type == "uf":
        return "uf"
    if o.type == "bool":
        return "flag"
    if o.type == "int":
        return "seconds"
    return "text" if o.enum_values else "optionalText"


def default(o: model.Option) -> object:
    """Return the default of an option. A text the contract has no value for, or the client fills in, is null."""
    return None if helper(o) in ("optionalText", "uf") else o.default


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
    read = f"{shared(p)}::{helper(o)}('{fn}', $options, '{o.name}', {lit(default(o))})"
    if not o.enum_values:
        return f"{o.name}: {read}"
    case = f"\\{p.ns}\\{names.pascal(o.name)}::tryFrom({read})"
    error = f"\\{p.ns}\\{p.error}::badArgument"
    bad = f"{error}('{fn}', '{o.name}', 'C-OPT-2', '{o.name} is not a known value')"
    return f"{o.name}: {case} ?? throw {bad}"


def argument(p: Package, d: model.Domain, f: model.Function, i: int) -> str:
    """Return argument i by name. A uf that is not text breaks C-NORM-9, or the rule of its domain (DEC-333)."""
    name, typ = f.params[i]["name"], f.params[i]["type"]
    record = model.record_name(typ)
    if record is not None:
        return f"{name}: self::{names.camel(record)}('{f.id}', '{name}', $args[{i}])"
    if name == "uf":
        return f"uf: {shared(p)}::argUf('{f.id}', $args[{i}], '{UF_RULES.get(d.id, 'C-NORM-9')}')"
    if typ in TEXT_TYPES:
        return f"{name}: {shared(p)}::argText('{name}', $args[{i}])"
    return f"{name}: $args[{i}]"


def call(p: Package, d: model.Domain, f: model.Function) -> str:
    """Return the call of one match arm.

    PHP reads named arguments in the order written: the options, the other arguments, then the value (C-SIG-12).
    """
    order = [*range(1, len(f.params)), 0] if f.params else []
    args = [*(option(p, f.id, o) for o in f.options), *(argument(p, d, f, i) for i in order)]
    return f"{cls(d)}::{f.op}({', '.join(args)})"


def helper_lines(p: Package, name: str) -> list[str]:
    """Return one Registry helper: the value when it has the type, its default when absent, else invalid_argument."""
    typ, test, want = HELPERS[name]
    rule = HELPER_RULE.get(name, "C-OPT-2")
    return [
        "    /** @param array<mixed> $given */",
        f"    public static function {name}(string $fn, array $given, string $name, {typ} $default): {typ}",
        "    {",
        "        $value = array_key_exists($name, $given) ? $given[$name] : $default;",
        "",
        f"        if ({test}) {{",
        "            return $value;",
        "        }",
        "",
        f'        throw \\{p.ns}\\{p.error}::badArgument($fn, $name, "{rule}", "{{$name}} {want}");',
        "    }",
        "",
    ]


def record_rules(record: str) -> tuple[str, str]:
    """Return the rule of a record argument that is not an object, and the rule of a field of it that is wrong."""
    named = RECORD_RULES.get(record)
    return (named, named) if named is not None else ("C-OPT-1", "C-OPT-2")


def record_field_readers(p: Package) -> list[str]:
    """Return the readers of a record's text fields: a field that is not text, or null when required, is refused."""
    error = f"\\{p.ns}\\{p.error}::badArgument"
    return [
        "    /** @param array<mixed> $given */",
        "    public static function requiredField(string $fn, array $given, string $name, string $rule): string",
        "    {",
        "        $value = $given[$name] ?? null;",
        "",
        "        if (is_string($value)) {",
        "            return $value;",
        "        }",
        "",
        f'        throw {error}($fn, $name, $rule, "bad {{$name}}");',
        "    }",
        "",
        "    /** @param array<mixed> $given */",
        "    public static function optionalField(string $fn, array $given, string $name, string $rule): ?string",
        "    {",
        "        $value = $given[$name] ?? null;",
        "",
        "        if ($value === null || is_string($value)) {",
        "            return $value;",
        "        }",
        "",
        f'        throw {error}($fn, $name, $rule, "bad {{$name}}");',
        "    }",
        "",
    ]


def record_lines(p: Package, d: model.Domain, record: str) -> list[str]:
    """Return the Registry function that builds a record argument from its JSON object, refusing an undeclared key."""
    whole, field = record_rules(record)
    rows: list[str] = []
    for name, t in d.types[record].items():
        reader = "optionalField" if model.inner(t, "optional") is not None else "requiredField"
        rows.append(f"            {name}: {shared(p)}::{reader}($fn, $given, '{name}', '{field}'),")
    return [
        f"    private static function {names.camel(record)}(string $fn, string $arg, mixed $json): \\{p.ns}\\{record}",
        "    {",
        "        if (!$json instanceof \\stdClass) {",
        f'            throw \\{p.ns}\\{p.error}::badArgument($fn, $arg, "{whole}", "{{$arg}} must be an object");',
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


def arg_readers(p: Package) -> list[str]:
    """Return the argument readers: a text argument (C-NORM-1, another type is NotText) and a uf (C-NORM-9)."""
    return [
        "    /** A text argument, which the function takes as a string (C-NORM-1), or NotText. */",
        "    public static function argText(string $name, mixed $value): string",
        "    {",
        "        if (\\is_string($value)) {",
        "            return $value;",
        "        }",
        "",
        f"        throw new \\{p.ns}\\Internal\\NotText($name);",
        "    }",
        "",
        "    /** A uf argument, which is text or invalid_argument naming uf and the rule (C-NORM-9). */",
        "    public static function argUf(string $fn, mixed $value, string $rule): string",
        "    {",
        "        if (\\is_string($value)) {",
        "            return $value;",
        "        }",
        "",
        f'        throw \\{p.ns}\\{p.error}::badArgument($fn, "uf", $rule, "uf must be a string");',
        "    }",
        "",
    ]


def readers(p: Package, domains: list[model.Domain]) -> str:
    """Return Readers.php: the readers the package's domains use, so a new domain touches it only for a new kind."""
    used = {helper(o) for d in domains for f in d.functions for o in f.options}
    text = any(x["type"] in TEXT_TYPES for d in domains for f in d.functions for x in f.params)
    records = any(model.records_in(d, [x["type"] for f in d.functions for x in f.params]) for d in domains)
    body = [
        *(arg_readers(p) if text else []),
        *(line for name in HELPERS if name in used for line in helper_lines(p, name)),
        *(record_field_readers(p) if records else []),
    ]
    return file(p, ["final class Readers", "{", *body])


def record_functions(p: Package, d: model.Domain) -> list[str]:
    """Return the record readers that the arguments of one domain use."""
    types = [x["type"] for f in d.functions for x in f.params]
    return [line for record in model.records_in(d, types) for line in record_lines(p, d, record)]


def file(p: Package, body: list[str]) -> str:
    """Return a PHP file of the package's Generated namespace."""
    head = ["<?php", "", f"// {model.HEADER}", "", "declare(strict_types=1);", "", f"namespace {p.ns}\\Generated;", ""]
    while body[-1] == "":
        body.pop()
    return "\n".join([*head, *body, "}", ""])


def registry(p: Package, domains: list[model.Domain]) -> str:
    """Return Registry.php, the index: it merges the areas' closures and declared options, and looks a function up."""
    return file(
        p,
        [
            "final class Registry",
            "{",
            "    /** @return array<string, \\Closure(array<mixed>, array<mixed>): mixed> */",
            "    private static function calls(): array",
            "    {",
            "        return [",
            *(f"            ...{registry_class(d)}::calls()," for d in domains),
            "        ];",
            "    }",
            "",
            "    /** @return array<string, list<string>> */",
            "    private static function declared(): array",
            "    {",
            "        return [",
            *(f"            ...{registry_class(d)}::options()," for d in domains),
            "        ];",
            "    }",
            "",
            "    /**",
            "     * @param array<mixed> $args",
            "     * @param array<mixed> $options",
            "     */",
            "    public static function call(string $fn, array $args, array $options): mixed",
            "    {",
            '        $call = self::calls()[$fn] ?? throw new \\LogicException("unknown function: {$fn}");',
            "",
            "        return $call($args, $options);",
            "    }",
            "",
            "    /** @return list<string> */",
            "    public static function options(string $fn): array",
            "    {",
            '        return self::declared()[$fn] ?? throw new \\LogicException("unknown function: {$fn}");',
            "    }",
            "",
            "    /** @return list<string> The names of the arguments of a function, in order. */",
            "    public static function params(string $fn): array",
            "    {",
            "        $areas = [",
            *(f"            ...{registry_class(d)}::params()," for d in domains),
            "        ];",
            "",
            '        return $areas[$fn] ?? throw new \\LogicException("unknown function: {$fn}");',
            "    }",
        ],
    )


def call_entry(p: Package, d: model.Domain, f: model.Function) -> str:
    """Return one entry of an area's calls: a closure over the arguments and options of one function."""
    return f"            '{f.id}' => static fn(array $args, array $options): mixed => {call(p, d, f)},"


def registry_area(p: Package, d: model.Domain) -> str:
    """Return <Domain>Registry.php: the closure of each function and its declared options, and the records it reads."""
    return file(
        p,
        [
            f"use {p.ns}\\{cls(d)};",
            "",
            f"final class {registry_class(d)}",
            "{",
            "    /** @return array<string, \\Closure(array<mixed>, array<mixed>): mixed> */",
            "    public static function calls(): array",
            "    {",
            "        return [",
            *(call_entry(p, d, f) for f in d.functions),
            "        ];",
            "    }",
            "",
            "    /** @return array<string, list<string>> The option names each function declares (C-OPT-1). */",
            "    public static function options(): array",
            "    {",
            "        return [",
            *(
                f"            {lit(f.id)} => {lit(sorted(o.name for o in f.options))},"
                for f in sorted(d.functions, key=lambda f: f.id)
            ),
            "        ];",
            "    }",
            "",
            "    /** @return array<string, list<string>> The names of the arguments of each function, in order. */",
            "    public static function params(): array",
            "    {",
            "        return [",
            *(
                f"            {lit(f.id)} => {lit([x['name'] for x in f.params])},"
                for f in sorted(d.functions, key=lambda f: f.id)
            ),
            "        ];",
            "    }",
            "",
            *record_functions(p, d),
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
    """Return Pins.php: the index whose check() returns the closures of every domain area."""
    return file(
        p,
        [
            "/** Signature pins: PHPStan (level max) checks each closure against its method. Tests call check(). */",
            "final class Pins",
            "{",
            "    /** @return list<\\Closure> */",
            "    public static function check(): array",
            "    {",
            "        return [",
            *(f"            ...{pins_class(d)}::check()," for d in domains),
            "        ];",
            "    }",
        ],
    )


def pins_area(p: Package, d: model.Domain) -> str:
    """Return <Domain>Pins.php: one typed closure per public signature of one domain, all returned by check()."""
    return file(
        p,
        [
            f"use {p.ns}\\{cls(d)};",
            "",
            f"final class {pins_class(d)}",
            "{",
            "    /** @return list<\\Closure> */",
            "    public static function check(): array",
            "    {",
            *(line for f in d.functions for line in pin(p, d, f)),
            "        return [",
            *(f"            ${pin_var(d, f)}," for f in d.functions),
            "        ];",
            "    }",
        ],
    )


# Tables the PHP classes read by key: one shared constant per listed column. A repeated key stops the generator.
CODE_KEYED = ("cbo", "cfop", "classTrib", "cid10", "cnae", "nbs", "areaCodes", "municipalities", "ncm", "serviceItem")
KEYED: dict[str, tuple[str, ...]] = {"data.banks": ("ispb", "code"), **{f"data.{t}": ("code",) for t in CODE_KEYED}}


def row_type(table: model.RowTable) -> str:
    """Return the PHP shape of one row, such as `string, string|null`; a cell is null where a row leaves it absent."""
    return ", ".join(
        ("list<string>" if model.is_list_column(table, i) else "string")
        + ("|null" if any(r[i] is None for r in table.rows) else "")
        for i in range(len(table.columns))
    )


def row_table(table: model.KeyTable | model.RowTable) -> model.RowTable:
    """Return a table of rows; a keyed table has no columns to group by."""
    if not isinstance(table, model.RowTable):
        msg = "a grouped table must have rows, not a key map"
        raise SystemExit(msg)
    return table


def text(cell: object) -> str:
    """Return a cell that must hold text; a list or an absent cell cannot be a key or a grouped value."""
    if not isinstance(cell, str):
        msg = f"a key or grouped value must be text, got {cell!r}"
        raise SystemExit(msg)
    return cell


def keyed_lines(name: str, table: model.RowTable, column: str, const: str) -> list[str]:
    """Return one constant of a row table keyed by one of its columns, one row per key."""
    i = table.columns.index(column)
    rows: list[str] = []
    seen: set[str] = set()
    for r in table.rows:
        if r[i] is None:
            continue
        key = text(r[i])
        if key in seen:
            msg = f"{name}: {column} {key!r} repeats; a keyed table holds one row per key"
            raise SystemExit(msg)
        seen.add(key)
        rows.append(f"        {lit(key)} => {lit(r)},")
    doc = f"    /** {table.rule}: keyed by {column}. @var array<array-key, array{{{row_type(table)}}}> */"
    return [doc, f"    public const {const} = [", *rows, "    ];", ""]


def table_lines(name: str, table: model.KeyTable | model.RowTable, keys: tuple[str, ...] = ()) -> list[str]:
    """Return one contract data table as public constants; `keys` are the columns to key rows by."""
    if isinstance(table, model.KeyTable):
        doc = f"    /** {table.rule} */"
        rows = [f"        {lit(k)} => {lit(v)}," for k, v in table.values.items()]
        return [doc, f"    public const {names.upper_snake(name)} = [", *rows, "    ];", ""]
    if keys:
        return [
            line
            for n, column in enumerate(keys)
            for line in keyed_lines(name, table, column, names.upper_snake(name if n == 0 else f"{name}_by_{column}"))
        ]
    doc = f"    /** {table.rule}: {', '.join(table.columns)}. @var list<array{{{row_type(table)}}}> */"
    rows = [f"        {lit(r)}," for r in table.rows]
    return [doc, f"    public const {names.upper_snake(name)} = [", *rows, "    ];", ""]


def group(table: model.RowTable, by: str, value: str) -> dict[str, list[str]]:
    """Return the values of one column under the key of another, in table order."""
    b, v = table.columns.index(by), table.columns.index(value)
    groups: dict[str, list[str]] = {}
    for r in table.rows:
        groups.setdefault(text(r[b]), []).append(text(r[v]))
    return groups


def grouped(d: model.Domain) -> list[tuple[str, dict[str, list[str]]]]:
    """Return the grouped indexes of a domain: each constant's name and its values by key, in table order."""
    if d.id == "areaCode":
        areas = row_table(d.tables["areaCodes"])
        return [("UFS_BY_DDD", group(areas, "ddd", "uf")), ("DDDS_BY_UF", group(areas, "uf", "ddd"))]
    if d.id == "municipality":
        areas = row_table(model.read_table(model.load_contract("areaCode").get("data", {})["areaCodes"]))
        return municipality_groups(row_table(d.tables["municipalities"]), areas)
    return []


def municipality_groups(muni: model.RowTable, areas: model.RowTable) -> list[tuple[str, dict[str, list[str]]]]:
    """Return the codes of each UF and of each DDD. An area code with no municipality row stops the generator."""
    missing = sorted({text(r[0]) for r in areas.rows} - {text(r[0]) for r in muni.rows})
    if missing:
        msg = f"areaCodes names {missing[0]!r}, which municipalities does not have"
        raise SystemExit(msg)
    return [("CODES_BY_UF", group(muni, "uf", "code")), ("CODES_BY_DDD", group(areas, "ddd", "code"))]


def group_lines(name: str, values: dict[str, list[str]]) -> list[str]:
    """Return one grouped index as a constant: each key holds its values as a list."""
    doc = "    /** the values of each key, in table order, grouped from the data tables */"
    rows = [f"        {lit(k)} => {lit(v)}," for k, v in values.items()]
    return [doc, f"    public const {name} = [", *rows, "    ];", ""]


def data_file(p: Package, d: model.Domain) -> str:
    """Return <Domain>Data.php: one public constant per contract data table. Only its own domain loads it."""
    consts = [
        line
        for name, table in d.tables.items()
        for line in table_lines(name, table, KEYED.get(str(d.contract.get("data", {})[name].get("table")), ()))
    ]
    consts += [line for name, values in grouped(d) for line in group_lines(name, values)]
    return file(p, [f"final class {cls(d)}Data", "{", *consts])


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Return every generated PHP file of both packages, by repo path."""
    out: dict[str, str] = {}
    for package, p in PACKAGES.items():
        own = [d for d in domains if d.package == package]
        areas = [d for d in own if d.functions]
        out[f"{p.out}/Registry.php"] = registry(p, areas)
        out[f"{p.out}/Readers.php"] = readers(p, areas)
        out[f"{p.out}/Pins.php"] = pins(p, areas)
        for d in areas:
            out[f"{p.out}/{registry_class(d)}.php"] = registry_area(p, d)
            out[f"{p.out}/{pins_class(d)}.php"] = pins_area(p, d)
        out.update({f"{p.out}/{cls(d)}Data.php": data_file(p, d) for d in own if d.tables})
    return out
