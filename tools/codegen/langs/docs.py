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
    options: str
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
        "no_errors": "Nenhum.",
        "no_examples": "Nenhum exemplo.",
        "rests_on": "Apoiado em",
        "function_head": ("Função", "Resumo", "Proveniência"),
        "index_title": "brasil-interface",
        "index_desc": "Validadores de documentos brasileiros em 10 linguagens, a partir de uma só especificação.",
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
        "no_errors": "None.",
        "no_examples": "No examples.",
        "rests_on": "Rests on",
        "function_head": ("Function", "Summary", "Provenance"),
        "index_title": "brasil-interface",
        "index_desc": "Brazilian document validators in 10 languages, from one spec.",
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

# C-ERR-1 meanings.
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


def fill(tpl: str, domain: str, op: str, option: str = "") -> str:
    """Expand naming.json placeholders such as {op:strip-is:snake}."""
    vals = {"domain": domain, "op": op, "option": option}

    def sub(m: re.Match[str]) -> str:
        ident = vals[m.group(1)]
        for step in m.group(2).split(":"):
            ident = STEPS[step](ident)
        return ident

    return PLACEHOLDER.sub(sub, tpl)


def namespace(cfg: LangNaming, domain: str) -> str:
    """Return the name a call is qualified with: the module's last segment, or the explicit namespace."""
    tpl = cfg.get("namespace") or cfg.get("importPrefix")
    if tpl is None:
        found = re.search(r"\{domain:[\w:-]+\}$", cfg["module"])
        if found is None:
            msg = f"module template {cfg['module']} does not end in a {{domain:...}} placeholder"
            raise SystemExit(msg)
        tpl = found.group(0)
    return fill(tpl, domain, "")


def option_name(lang: str, name: str) -> str:
    """Return an option's name in the language's style."""
    case: dict[str, Callable[[str], str]] = {
        "python": names.snake,
        "rust": names.snake,
        "ruby": names.snake,
        "elixir": names.snake,
        "go": names.pascal,
    }
    return case.get(lang, names.camel)(name)


def option_args(lang: str, cfg: LangNaming, fn: model.Function, ns: str) -> str:
    """Return the options argument in the language's style (naming.json `options`); each value is an ellipsis."""
    style = cfg["options"].split(":")[0]
    keys = [option_name(lang, o.name) for o in fn.options]
    if style == "object":
        return "{ " + ", ".join(f"{k}: …" for k in keys) + " }"
    if style == "keyword-only":
        return ", ".join(f"{k}=…" for k in keys)
    if style == "record-builder":
        return f"{names.pascal(fn.op)}Options.builder()" + "".join(f".{k}(…)" for k in keys) + ".build()"
    if style == "functional-options":
        tpl = cfg["options"].split(":", 1)[1]
        return ", ".join(f"{ns}.{fill(tpl, fn.domain, fn.op, o.name)}(…)" for o in fn.options)
    if style == "struct-default":
        return f"{names.pascal(fn.op)}Options {{ " + ", ".join(f"{k}: …" for k in keys) + ", ..Default::default() }"
    return ", ".join(f"{k}: …" for k in keys)


def signature(lang: str, fn: model.Function) -> str:
    """Return the call signature of a function in one language."""
    cfg = NAMING["languages"][lang]
    ns = namespace(cfg, fn.domain)
    base = cfg["predicate"] if fn.kind == "predicate" else cfg["function"]
    name = fill(cfg["withOptions"] if fn.options and "withOptions" in cfg else base, fn.domain, fn.op)
    args: list[str] = []
    if fn.params:
        args.append("$v" if lang == "php" else "v")
    if fn.options:
        args.append(option_args(lang, cfg, fn, ns))
    return f"{ns}{SEPARATOR.get(lang, '.')}{name}({', '.join(args)})"


def cli_signature(fn: model.Function) -> str:
    """Return the CLI command line of a function, with its flags."""
    parts = [fill(CLI_COMMAND, fn.domain, fn.op)]
    if fn.params:
        parts.append("VALUE")
    for o in fn.options:
        flag = "--" + names.kebab(o.name)
        if o.type.startswith("enum<"):
            parts.append(f"[{flag} <{'|'.join(o.enum_values)}>]")
        else:
            parts.append(f"[{flag}]")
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

    prov = f"**{t['provenance']}:** `{fn.provenance}`. {PROV[fn.provenance][lk]}"
    ids = list(dict.fromkeys(s["id"] for rid in fn.rules for s in rules[rid]["sources"]))
    if fn.provenance == "consensus" and ids:
        prov += f" {t['rests_on']}: " + "; ".join(SOURCES.get(i, i) for i in ids) + "."
    lines += [prov, ""]

    if fn.kind == "generate":
        lines += [":::caution", t["test_only"], ":::", ""]
    lines += [f"[{t['behaviour']}]({BEHAVIOUR_URL.format(d=fn.domain)})", ""]

    lines += [f"## {t['signature']}", ""]
    rows = [[name, f"`{signature(lang, fn)}`"] for name, lang in SIGNATURE_LANGS]
    rows.append(["CLI", f"`{cli_signature(fn)}`"])
    lines += [*table((t["language"], t["signature"]), rows), ""]

    if fn.options:
        lines += [f"## {t['options']}", ""]
        rule_of = {o["name"]: o.get("rule") or "—" for o in raw.get("options", [])}
        rows = [[f"`{o.name}`", o.type, js(o.default), rule_of[o.name]] for o in fn.options]
        lines += [*table(t["option_head"], rows), ""]

    lines += [f"## {t['errors']}", ""]
    if fn.errors:
        lines += [f"- `{kind}`: {ERRORS[kind][lk]}" for kind in fn.errors] + [""]
    else:
        lines += [t["no_errors"], ""]

    lines += [f"## {t['rules']}", ""]
    rows: list[list[str]] = []
    for rid in fn.rules:
        r = rules[rid]
        srcs = "; ".join(source_cell(s) for s in r["sources"]) or "—"
        rows.append([f"`{rid}`", r["text"][lk], srcs, r["provenance"]])
    lines += [*table(t["rule_head"], rows), ""]

    lines += [f"## {t['examples']}", ""]
    rows: list[list[str]] = []
    for case in model.cases(fn.domain):
        if case["fn"] != fn.id:
            continue
        exp = case["expect"]
        if "returns" in exp:
            result = js(exp["returns"])
        elif "error" in exp:
            result = f"{t['error']}: `{exp['error']['kind']}`"
        else:
            continue
        args = ", ".join(js(a, clip=True) for a in case["args"]) or "—"
        opts = js(case["options"]) if "options" in case else "—"
        rows.append([args, opts, result, case["source"]["kind"]])
    lines += table(t["example_head"], rows) if rows else [t["no_examples"]]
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
