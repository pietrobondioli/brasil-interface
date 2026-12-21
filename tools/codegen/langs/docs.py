"""Starlight docs backend: JSON data layer + thin MDX pages for PT-BR and EN.

PT-BR is the root locale and normative (C-DOC-1); EN lives under en/. Signatures and
naming come from naming.json through names.py. Run through tools.codegen.main.
"""

import json
import re
from collections.abc import Callable
from typing import Any, NotRequired, TypedDict, cast

from tools.codegen import model, names
from tools.codegen.langs._docs_snippets import LANG_SPECS, SEPARATOR, SnippetCtx, build_examples, build_snippets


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


NAMING = cast("Naming", json.loads((model.ROOT / "spec/conventions/naming.json").read_text()))
SOURCE_FILE = cast(
    "dict[str, list[dict[str, Any]]]", json.loads((model.ROOT / "spec/catalog/sources.json").read_text())
)
SOURCES_BY_ID: dict[str, dict[str, Any]] = {s["id"]: s for s in SOURCE_FILE["sources"]}
CLI_COMMAND = cast("dict[str, str]", NAMING["languages"]["cli"])["command"]
REPO_BLOB = "https://github.com/pietrobondioli/brasil-interface/blob/main"
BEHAVIOUR_URL = f"{REPO_BLOB}/spec/domains/{{d}}/rules.pt-br.md"
CASES_URL = f"{REPO_BLOB}/spec/cases/{{d}}.json"
SITE = "docs/src/content/docs"
DATA_DIR = "docs/src/data/generated"
TIER_SECONDARY = 2

INDEX_META = {
    "pt-BR": (
        "brasil-interface",
        "Documentos, pagamentos e dados do Brasil. Uma especificação, 10 linguagens, provada em Lean 4.",
    ),
    "en": (
        "brasil-interface",
        "Brazilian documents, payments and public data. One spec, 10 languages, proven in Lean 4.",
    ),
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

PLACEHOLDER = re.compile(r"\{(\w+):([\w:-]+)\}")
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


def call_name(lang: str, d: model.Domain, fn: model.Function, *, with_options: bool = True) -> str:
    """Return the bare function or method identifier in one language."""
    cfg = NAMING["languages"][lang]
    base = cfg["predicate"] if fn.kind == "predicate" else cfg["function"]
    with_opt_tpl = cfg.get("withOptions")
    name = fill(with_opt_tpl if (with_options and fn.options and with_opt_tpl) else base, fn.domain, fn.op)
    if d.package == "apis" and lang == "csharp":
        name += "Async"
    return name


def signature(lang: str, d: model.Domain, fn: model.Function) -> str:
    """Return the call signature of a function in one language."""
    name = call_name(lang, d, fn, with_options=True)
    args = [("$" if lang == "php" else "") + local_name(lang, p["name"]) for p in fn.params]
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


def proof_path(domain_id: str) -> str | None:
    """Return the repo-relative Lean module path when a domain has formal coverage."""
    candidate = model.ROOT / "proofs/Brasil" / f"{names.pascal(domain_id)}.lean"
    if candidate.is_file():
        return candidate.relative_to(model.ROOT).as_posix()
    return None


def rule_anchor(rule_id: str) -> str:
    """Return the stable lowercase HTML anchor ID for a rule (e.g. cpf.R3 -> cpf-r3)."""
    return rule_id.lower().replace(".", "-")


def _build_function_data(d: model.Domain, fn: model.Function, all_cases: list[model.Case]) -> dict[str, Any]:
    """Serialize one function's full metadata, snippets, rules, and examples for catalog.json."""
    raw = d.contract["functions"][fn.op]
    rules_by_id = {r["id"]: r for r in d.contract["rules"]}
    rule_of = {o["name"]: o.get("rule") for o in raw.get("options", [])}
    src_ids = list(dict.fromkeys(s["id"] for rid in fn.rules for s in rules_by_id[rid]["sources"]))
    prov_sources = [
        {
            "id": sid,
            "title": SOURCES_BY_ID[sid]["title"] if sid in SOURCES_BY_ID else sid,
            "tier": SOURCES_BY_ID[sid].get("tier") if sid in SOURCES_BY_ID else None,
            "status": SOURCES_BY_ID[sid].get("status") if sid in SOURCES_BY_ID else None,
        }
        for sid in src_ids
    ]
    rule_list = [
        {
            "id": rid,
            "anchor": rule_anchor(rid),
            "text": rules_by_id[rid]["text"],
            "provenance": rules_by_id[rid]["provenance"],
            "sources": [
                {
                    "id": s["id"],
                    "locator": s["locator"],
                    "status": s["status"],
                    "title": SOURCES_BY_ID[s["id"]]["title"] if s["id"] in SOURCES_BY_ID else s["id"],
                    "tier": SOURCES_BY_ID[s["id"]].get("tier") if s["id"] in SOURCES_BY_ID else None,
                }
                for s in rules_by_id[rid]["sources"]
            ],
        }
        for rid in fn.rules
    ]
    sigs = [
        {
            "lang": lang,
            "label": label,
            "signature": cli_signature(fn) if lang == "cli" else signature(lang, d, fn),
        }
        for lang, label, _ in LANG_SPECS
    ]
    cli_cmd = fill(CLI_COMMAND, fn.domain, fn.op)
    ctx: SnippetCtx = {
        "naming": cast("dict[str, Any]", NAMING),
        "call_name_fn": call_name,
        "ns_fn": namespace,
        "cli_cmd": cli_cmd,
    }
    return {
        "id": fn.id,
        "domain": fn.domain,
        "op": fn.op,
        "slug": f"{fn.domain.lower()}/{fn.op.lower()}",
        "kind": fn.kind,
        "package": d.package,
        "provenance": fn.provenance,
        "mcpTool": fn.mcp_tool,
        "canFail": fn.can_fail,
        "summary": fn.summary,
        "returns": fn.returns,
        "params": fn.params,
        "options": [
            {"name": o.name, "type": o.type, "default": o.default, "rule": rule_of[o.name]} for o in fn.options
        ],
        "errors": [{"kind": k, "description": ERRORS[k]} for k in fn.errors],
        "provenanceSources": prov_sources,
        "rules": rule_list,
        "signatures": sigs,
        "snippets": build_snippets(d, fn, all_cases, ctx),
        "examples": build_examples(all_cases, fn),
    }


def _build_catalog(domains: list[model.Domain]) -> dict[str, Any]:
    """Serialize all domains and functions for docs/src/data/generated/catalog.json."""
    out_domains: list[dict[str, Any]] = []
    for d in domains:
        all_cases = model.cases(d.id)
        pfile = proof_path(d.id)
        out_domains.append(
            {
                "id": d.id,
                "package": d.package,
                "title": d.contract["title"],
                "summary": d.contract["summary"],
                "proofFile": pfile,
                "proofUrl": f"{REPO_BLOB}/{pfile}" if pfile is not None else None,
                "behaviourUrl": BEHAVIOUR_URL.format(d=d.id),
                "casesUrl": CASES_URL.format(d=d.id),
                "functions": [_build_function_data(d, fn, all_cases) for fn in d.functions],
            }
        )
    return {"header": model.HEADER, "domains": out_domains}


def _build_sources(domains: list[model.Domain]) -> dict[str, Any]:
    """Enrich spec/catalog/sources.json with reverse links to citing rules and functions."""
    cited_by: dict[str, list[dict[str, Any]]] = {}
    for d in domains:
        fn_by_rule: dict[str, list[str]] = {}
        for fn in d.functions:
            for rid in fn.rules:
                fn_by_rule.setdefault(rid, []).append(fn.id)
        for r in d.contract["rules"]:
            for s in r["sources"]:
                cited_by.setdefault(s["id"], []).append(
                    {"domain": d.id, "ruleId": r["id"], "fnIds": fn_by_rule.get(r["id"], [])}
                )
    enriched = [{**src, "citedBy": cited_by.get(src["id"], [])} for src in SOURCE_FILE["sources"]]
    return {"header": model.HEADER, "sources": enriched}


def _build_stats(domains: list[model.Domain]) -> dict[str, Any]:
    """Compute live, verifiable repository counts for the landing page metrics strip."""
    spec_dirs = [p for p in (model.ROOT / "spec/domains").iterdir() if p.is_dir()]
    total_cases = sum(len(model.cases(d.id)) for d in domains)
    funcs = [fn for d in domains for fn in d.functions]
    srcs = SOURCE_FILE["sources"]
    evidence_files = sum(1 for p in (model.ROOT / "spec/evidence").rglob("*") if p.is_file())
    lean_files = sum(1 for _ in (model.ROOT / "proofs").rglob("*.lean"))
    lean_domains = sum(1 for d in domains if proof_path(d.id) is not None)
    return {
        "header": model.HEADER,
        "languages": len(LANG_SPECS) - 1,
        "domains": len(domains),
        "totalSpecDomains": len(spec_dirs),
        "pendingDomains": len(spec_dirs) - len(domains),
        "functions": len(funcs),
        "coreFunctions": sum(1 for d in domains if d.package == "core" for _ in d.functions),
        "apisFunctions": sum(1 for d in domains if d.package == "apis" for _ in d.functions),
        "cases": total_cases,
        "sourcesTotal": len(srcs),
        "sourcesTier1": sum(1 for s in srcs if s.get("tier") == 1),
        "sourcesTier2": sum(1 for s in srcs if s.get("tier") == TIER_SECONDARY),
        "sourcesRead": sum(1 for s in srcs if s.get("status") == "read"),
        "evidenceFiles": evidence_files,
        "leanFiles": lean_files,
        "leanDomains": lean_domains,
        "coreRuntimeDeps": 0,
    }


def _function_mdx(locale: str, fn: model.Function, import_prefix: str) -> str:
    """Return a thin MDX wrapper that delegates rendering to FunctionPage.astro."""
    return "\n".join(
        [
            "---",
            f"title: {json.dumps(fn.id)}",
            f"description: {json.dumps(fn.summary[locale], ensure_ascii=False)}",
            "---",
            f"{{/* {model.HEADER} */}}",
            "",
            f'import FunctionPage from "{import_prefix}/components/FunctionPage.astro";',
            "",
            f'<FunctionPage locale="{locale}" domain="{fn.domain}" op="{fn.op}" />',
            "",
        ]
    )


def _index_mdx(locale: str, import_prefix: str) -> str:
    """Return the thin MDX splash landing page wrapper for one locale."""
    title, desc = INDEX_META[locale]
    return "\n".join(
        [
            "---",
            f"title: {json.dumps(title)}",
            f"description: {json.dumps(desc, ensure_ascii=False)}",
            "template: splash",
            "---",
            f"{{/* {model.HEADER} */}}",
            "",
            f'import LandingPage from "{import_prefix}/components/LandingPage.astro";',
            "",
            f'<LandingPage locale="{locale}" />',
            "",
        ]
    )


# locale -> (content subdirectory under SITE, folder for function pages, relative import path to docs/src)
PAGES = {
    "pt-BR": ("", "funcoes", "../../../.."),
    "en": ("en/", "functions", "../../../../.."),
}
INDEX_IMPORTS = {"pt-BR": "../..", "en": "../../.."}


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Render generated JSON data files, thin function MDX pages, and splash index pages."""
    files: dict[str, str] = {
        f"{DATA_DIR}/catalog.json": json.dumps(_build_catalog(domains), ensure_ascii=False, indent=2) + "\n",
        f"{DATA_DIR}/stats.json": json.dumps(_build_stats(domains), ensure_ascii=False, indent=2) + "\n",
        f"{DATA_DIR}/sources.json": json.dumps(_build_sources(domains), ensure_ascii=False, indent=2) + "\n",
    }
    for locale, (sub, folder, fn_import) in PAGES.items():
        base = f"{SITE}/{sub}"
        for d in domains:
            for fn in d.functions:
                files[f"{base}{folder}/{fn.domain}/{fn.op}.mdx"] = _function_mdx(locale, fn, fn_import)
        files[f"{base}index.mdx"] = _index_mdx(locale, INDEX_IMPORTS[locale])
    return files
