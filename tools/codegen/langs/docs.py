"""Starlight docs backend: one page per function per locale, and an index per locale.

PT-BR is the root locale and normative (C-DOC-1); EN lives under en/. Signatures come
from naming.json through names.py. Run through tools.codegen.main.
"""

import json
import re
from collections.abc import Callable
from typing import NotRequired, TypedDict, cast

from tools.codegen import model, names


class LangNaming(TypedDict):
    """The naming template of one language in naming.json (only the keys the docs read)."""

    module: str
    function: str
    predicate: str
    namespace: NotRequired[str]
    importPrefix: NotRequired[str]
    withOptions: NotRequired[str]


class Naming(TypedDict):
    """naming.json."""

    languages: dict[str, LangNaming]


class Labels(TypedDict):
    """The fixed text of the docs pages, in one locale."""

    signature: str
    language: str
    provenance: str
    test_only: str
    behaviour: str
    options: str
    option_head: tuple[str, str, str, str]
    errors: str
    rules: str
    rule_head: tuple[str, str, str, str]
    examples: str
    example_head: tuple[str, str, str, str]
    error: str
    package: str
    timeout_unit: str
    no_errors: str
    no_examples: str
    rests_on: str
    function_head: tuple[str, str, str]
    index_title: str
    index_desc: str


NAMING = cast("Naming", json.loads((model.ROOT / "spec/conventions/naming.json").read_text()))
SOURCE_FILE = cast(
    "dict[str, list[dict[str, str]]]", json.loads((model.ROOT / "spec/catalog/sources.json").read_text())
)
SOURCES = {s["id"]: s["title"] for s in SOURCE_FILE["sources"]}
# The cli entry of naming.json has `command`, not the language keys.
CLI_COMMAND = cast("dict[str, str]", NAMING["languages"]["cli"])["command"]
BEHAVIOUR_URL = "https://github.com/pietrobondioli/brasil-interface/blob/main/spec/domains/{d}/rules.pt-br.md"
SITE = "docs/src/content/docs"
CLIP_AT = 80

T: dict[str, Labels] = {
    "pt-BR": {
        "signature": "Assinatura",
        "language": "Linguagem",
        "provenance": "Proveniência",
        "test_only": "Só para dados de teste.",
        "behaviour": "Regras de comportamento (PT-BR, normativo)",
        "options": "Opções",
        "option_head": ("Nome", "Tipo", "Padrão", "Regra"),
        "errors": "Erros",
        "rules": "Regras",
        "rule_head": ("Id", "Enunciado", "Fonte", "Proveniência"),
        "examples": "Exemplos",
        "example_head": ("Entrada", "Opções", "Resultado", "Tipo de fonte"),
        "error": "erro",
        "package": "Pacote",
        "timeout_unit": "`timeout` está em segundos no contrato. Cada linguagem usa o seu tipo de duração; "
        "TypeScript e Elixir usam milissegundos (C-NET-2).",
        "no_errors": "Nenhum.",
        "no_examples": "Nenhum exemplo.",
        "rests_on": "Apoiado em",
        "function_head": ("Função", "Resumo", "Proveniência"),
        "index_title": "brasil-interface",
        "index_desc": "Documentos, datas, valores, pagamentos e APIs públicas do Brasil em 10 linguagens, "
        "a partir de uma só especificação.",
    },
    "en": {
        "signature": "Signature",
        "language": "Language",
        "provenance": "Provenance",
        "test_only": "Test data only.",
        "behaviour": "Behaviour rules (PT-BR, normative)",
        "options": "Options",
        "option_head": ("Name", "Type", "Default", "Rule"),
        "errors": "Errors",
        "rules": "Rules",
        "rule_head": ("Id", "Statement", "Source", "Provenance"),
        "examples": "Examples",
        "example_head": ("Input", "Options", "Result", "Source kind"),
        "error": "error",
        "package": "Package",
        "timeout_unit": "`timeout` is in seconds in the contract. Each language uses its own duration type; "
        "TypeScript and Elixir use milliseconds (C-NET-2).",
        "no_errors": "None.",
        "no_examples": "No examples.",
        "rests_on": "Rests on",
        "function_head": ("Function", "Summary", "Provenance"),
        "index_title": "brasil-interface",
        "index_desc": "Brazilian documents, dates, amounts, payments and public APIs in 10 languages, from one spec.",
    },
}

# C-PROV-1 meanings, one line each.
PROV = {
    "official": {
        "pt-BR": "Toda regra normativa desta função se apoia em fonte de nível 1 (lei, decreto, resolução, "
        "manual oficial ou decisão do STF).",
        "en": "Every normative rule of this function rests on a Tier 1 source (law, decree, resolution, "
        "official manual or STF ruling).",
    },
    "consensus": {
        "pt-BR": "Ao menos uma regra se apoia só em fontes de nível 2 (validadores de dados abertos, "
        "docs de adquirentes e ERPs, guias secundários).",
        "en": "At least one rule rests only on Tier 2 sources (open-data validators, acquirer and ERP docs, "
        "secondary guides).",
    },
}

# The two packages (C-NET-4).
PACKAGES = {
    "core": {"pt-BR": "`core`, sem acesso à rede", "en": "`core`, no network access"},
    "apis": {"pt-BR": "`apis`, que chama a API pela rede", "en": "`apis`, which calls the API over the network"},
}

# C-ERR-1 and C-ERR-2 meanings.
ERRORS = {
    "invalid_input": {
        "pt-BR": "o valor tem tipo, tamanho ou formato errado depois da normalização.",
        "en": "the value has the wrong type, is empty, or has the wrong shape after normalisation.",
    },
    "invalid_check_digit": {
        "pt-BR": "o formato está certo, mas o dígito verificador está errado.",
        "en": "the shape is right, but the check digit is wrong.",
    },
    "invalid_argument": {
        "pt-BR": "um parâmetro que não é o valor (opção, UF, data) está errado. É erro de programação.",
        "en": "a parameter other than the value (option, UF, date) is wrong. It is a programming error.",
    },
    "unsupported": {
        "pt-BR": "o valor é bem formado, mas a biblioteca não tem regra ou dado para ele de propósito "
        "(suspensão com `DEC-n`).",
        "en": "the value is well formed, but the library has no rule or data for it on purpose "
        "(a hold, named by a `DEC-n`).",
    },
    "out_of_range": {
        "pt-BR": "valor numérico ou de data fora da faixa suportada.",
        "en": "a numeric or date value is outside the supported range.",
    },
    "network": {
        "pt-BR": "a conexão falhou (DNS, TLS ou rede).",
        "en": "the connection failed (DNS, TLS or network).",
    },
    "timeout": {
        "pt-BR": "a resposta não chegou inteira dentro de `timeout`.",
        "en": "the whole reply did not arrive within `timeout`.",
    },
    "not_found": {
        "pt-BR": "a API respondeu 404.",
        "en": "the API answered 404.",
    },
    "rate_limited": {
        "pt-BR": "a API respondeu 429. O erro traz `retryAfter` quando a resposta informa a espera.",
        "en": "the API answered 429. The error has `retryAfter` when the reply says how long to wait.",
    },
    "upstream": {
        "pt-BR": "a API respondeu outro status, um redirecionamento, ou um corpo fora do formato esperado.",
        "en": "the API answered another status, a redirect, or a body outside the expected shape.",
    },
}

SIGNATURE_LANGS = [
    ("TypeScript", "ts"),
    ("Python", "python"),
    ("Java", "java"),
    ("PHP", "php"),
    ("C#", "csharp"),
    ("Go", "go"),
    ("Rust", "rust"),
    ("Ruby", "ruby"),
    ("Dart", "dart"),
    ("Elixir", "elixir"),
]
SEPARATOR = {"php": "::", "rust": "::"}
PLACEHOLDER = re.compile(r"\{(\w+):([\w:-]+)\}")
# Each template step: the naming.json case name, to the function that applies it.
STEPS: dict[str, Callable[[str], str]] = {
    "camel": names.camel,
    "pascal": names.pascal,
    "snake": names.snake,
    "kebab": names.kebab,
    "lower": names.lower,
    "strip-is": names.strip_is,
}


def fill(tpl: str, domain: str, op: str) -> str:
    """Expand naming.json placeholders such as {op:strip-is:snake}."""
    vals = {"domain": domain, "op": op}

    def sub(m: re.Match[str]) -> str:
        ident = vals[m.group(1)]
        for step in m.group(2).split(":"):
            ident = STEPS[step](ident)
        return ident

    return PLACEHOLDER.sub(sub, tpl)


def namespace(lang: str, domain: str) -> str:
    """Return the name a call is qualified with: the module's last segment, or the explicit namespace."""
    cfg = NAMING["languages"][lang]
    tpl = cfg.get("namespace") or cfg.get("importPrefix")
    if tpl is None:
        found = re.search(r"\{domain:[\w:-]+\}$", cfg["module"])
        if found is None:
            msg = f"module template {cfg['module']} does not end in a {{domain:...}} placeholder"
            raise SystemExit(msg)
        tpl = found.group(0)
    return names.module(lang, domain) if tpl == "{domain:pascal}" else fill(tpl, domain, "")


def local_name(lang: str, name: str) -> str:
    """Return a parameter or an option by name, in the language's style."""
    return names.snake(name) if lang in {"python", "rust", "ruby", "elixir"} else names.camel(name)


def go_option(d: model.Domain, fn: model.Function, option: str) -> str:
    """Return the Go constructor of an option. Two functions that share its name each get their own."""
    if d.package == "apis":
        return f"brasilinterfaceapis.With{names.pascal(option)}"
    shared = sum(any(o.name == option for o in f.options) for f in d.functions) > 1
    return f"{names.lower(d.id)}.{names.pascal(fn.op) if shared else ''}With{names.pascal(option)}"


def option_args(lang: str, d: model.Domain, fn: model.Function) -> str:
    """Return the options argument in the language's style; each value is an ellipsis."""
    keys = [local_name(lang, o.name) for o in fn.options]
    own = f"{namespace(lang, d.id)}{SEPARATOR.get(lang, '.')}{names.pascal(fn.op)}Options"
    typ = "ClientOptions" if d.package == "apis" else own
    styles: dict[str, Callable[[], str]] = {
        "ts": lambda: "{ " + ", ".join(f"{k}: …" for k in keys) + " }",
        "python": lambda: ", ".join(f"{k}=…" for k in keys),
        "java": lambda: f"{typ}.builder()" + "".join(f".{k}(…)" for k in keys) + ".build()",
        "csharp": lambda: f"new {typ} {{ " + ", ".join(f"{names.pascal(k)} = …" for k in keys) + " }",
        "go": lambda: ", ".join(f"{go_option(d, fn, o.name)}(…)" for o in fn.options),
        "rust": lambda: f"{typ} {{ " + ", ".join(f"{k}: …" for k in keys) + ", ..Default::default() }",
    }
    return styles.get(lang, lambda: ", ".join(f"{k}: …" for k in keys))()


def signature(lang: str, d: model.Domain, fn: model.Function) -> str:
    """Return the call signature of a function in one language."""
    cfg = NAMING["languages"][lang]
    base = cfg["predicate"] if fn.kind == "predicate" else cfg["function"]
    name = fill(cfg["withOptions"] if fn.options and "withOptions" in cfg else base, fn.domain, fn.op)
    args = [("$" if lang == "php" else "") + local_name(lang, p["name"]) for p in fn.params]
    if d.package == "apis" and lang == "csharp":
        name += "Async"
    if d.package == "apis" and lang == "go":
        args.insert(0, "ctx")
    if fn.options:
        args.append(option_args(lang, d, fn))
    return f"{namespace(lang, d.id)}{SEPARATOR.get(lang, '.')}{name}({', '.join(args)})"


def cli_signature(fn: model.Function) -> str:
    """Return the CLI command line of a function, with its flags."""
    parts = [fill(CLI_COMMAND, fn.domain, fn.op), *(f"<{p['name']}>" for p in fn.params)]
    for o in fn.options:
        flag = "--" + names.kebab(o.name)
        value = "" if o.type == "bool" else f" <{'|'.join(o.enum_values) or names.kebab(o.name)}>"
        parts.append(f"[{flag}{value}]")
    return " ".join(parts)


def cell(text: str) -> str:
    """Escape a table cell: a pipe would end the cell."""
    return text.replace("|", "\\|")


def table(head: tuple[str, ...], rows: list[list[str]]) -> list[str]:
    """Return a Markdown table: header, separator, then one line per row."""
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(cell(c) for c in row) + " |" for row in rows]
    return out


def js(value: object, *, clip: bool = False) -> str:
    """Return a value as JSON in code marks; with `clip`, a long value is cut short."""
    text = json.dumps(value, ensure_ascii=False)
    if clip and len(text) > CLIP_AT:
        text = text[:60] + f"… ({len(text)} chars)"
    return "`" + text + "`"


def source_cell(src: model.RuleSource) -> str:
    """Return the Sources cell of one rule source: its locator and its status."""
    loc = src["locator"] if src["id"] in src["locator"] else f"`{src['id']}` {src['locator']}"
    return f"{loc} · {src['status']}"


def rule_rows(locale: str, d: model.Domain, fn: model.Function) -> list[list[str]]:
    """Return the rows of the rules table of a function."""
    rules = {r["id"]: r for r in d.contract["rules"]}
    rows: list[list[str]] = []
    for rid in fn.rules:
        r = rules[rid]
        srcs = "; ".join(source_cell(s) for s in r["sources"]) or "—"
        rows.append([f"`{rid}`", r["text"][locale], srcs, r["provenance"]])
    return rows


def example_rows(locale: str, fn: model.Function) -> list[list[str]]:
    """Return the rows of the examples table of a function: its cases with a fixed result."""
    rows: list[list[str]] = []
    for case in model.cases(fn.domain):
        exp = case["expect"]
        if case["fn"] != fn.id:
            continue
        if "returns" in exp:
            result = js(exp["returns"])
        elif "error" in exp:
            result = f"{T[locale]['error']}: `{exp['error']['kind']}`"
        else:
            continue
        args = ", ".join(js(a, clip=True) for a in case["args"]) or "—"
        opts = js(given) if (given := case.get("options")) else "—"
        rows.append([args, opts, result, case["source"]["kind"]])
    return rows


def function_page(locale: str, d: model.Domain, fn: model.Function) -> str:
    """Return the page of one function in one locale."""
    t, lk = T[locale], locale
    raw = d.contract["functions"][fn.op]
    rules = {r["id"]: r for r in d.contract["rules"]}
    lines = [
        "---",
        f"title: {json.dumps(fn.id)}",
        f"description: {json.dumps(fn.summary[lk], ensure_ascii=False)}",
        "---",
        f"<!-- {model.HEADER} -->",
        "",
        fn.summary[lk],
        "",
    ]

    lines += [f"**{t['package']}:** {PACKAGES[d.package][lk]}.", ""]
    prov = f"**{t['provenance']}:** `{fn.provenance}`. {PROV[fn.provenance][lk]}"
    ids = list(dict.fromkeys(s["id"] for rid in fn.rules for s in rules[rid]["sources"]))
    if fn.provenance == "consensus" and ids:
        prov += f" {t['rests_on']}: " + "; ".join(SOURCES.get(i, i) for i in ids) + "."
    lines += [prov, ""]

    if fn.kind == "generate":
        lines += [":::caution", t["test_only"], ":::", ""]
    lines += [f"[{t['behaviour']}]({BEHAVIOUR_URL.format(d=fn.domain)})", ""]

    lines += [f"## {t['signature']}", ""]
    rows = [[name, f"`{signature(lang, d, fn)}`"] for name, lang in SIGNATURE_LANGS]
    rows.append(["CLI", f"`{cli_signature(fn)}`"])
    lines += [*table((t["language"], t["signature"]), rows), ""]

    if fn.options:
        lines += [f"## {t['options']}", ""]
        rule_of = {o["name"]: o.get("rule") or "—" for o in raw.get("options", [])}
        rows = [
            [f"`{o.name}`", o.type, "—" if o.default is None else js(o.default), rule_of[o.name]] for o in fn.options
        ]
        lines += [*table(t["option_head"], rows), ""]
        if d.package == "apis":
            lines += [t["timeout_unit"], ""]

    lines += [f"## {t['errors']}", ""]
    if fn.errors:
        lines += [f"- `{kind}`: {ERRORS[kind][lk]}" for kind in fn.errors] + [""]
    else:
        lines += [t["no_errors"], ""]

    lines += [f"## {t['rules']}", "", *table(t["rule_head"], rule_rows(locale, d, fn)), ""]
    rows = example_rows(locale, fn)
    lines += [f"## {t['examples']}", "", *(table(t["example_head"], rows) if rows else [t["no_examples"]])]
    return "\n".join([*lines, ""])


def index_page(locale: str, domains: list[model.Domain], prefix: str) -> str:
    """Return the index page of one locale: one table per domain, linking each function."""
    t = T[locale]
    lines = [
        "---",
        f"title: {json.dumps(t['index_title'])}",
        f"description: {json.dumps(t['index_desc'], ensure_ascii=False)}",
        "---",
        f"<!-- {model.HEADER} -->",
        "",
        t["index_desc"],
        "",
    ]
    for d in domains:
        lines += [f"## {d.contract['title'][locale]}", ""]
        # Astro lowercases content slugs, so the links use lowercase segments.
        rows = [
            [f"[`{fn.id}`]({prefix}/{fn.domain.lower()}/{fn.op.lower()}/)", fn.summary[locale], fn.provenance]
            for fn in d.functions
        ]
        lines += [*table(t["function_head"], rows), ""]
    return "\n".join(lines)


# locale -> (content subdirectory under SITE, folder for function pages)
PAGES = {"pt-BR": ("", "funcoes"), "en": ("en/", "functions")}


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Render the function pages and the index of every locale."""
    files: dict[str, str] = {}
    for locale, (sub, folder) in PAGES.items():
        base = f"{SITE}/{sub}"
        for d in domains:
            for fn in d.functions:
                files[f"{base}{folder}/{fn.domain}/{fn.op}.md"] = function_page(locale, d, fn)
        files[f"{base}index.md"] = index_page(locale, domains, f"/{sub}{folder}")
    return files
