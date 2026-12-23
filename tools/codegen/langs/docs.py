"""Starlight docs backend: thin MDX pages for PT-BR, EN and ES, and the JSON data layer (site_data).

PT-BR is the root locale and normative (C-DOC-1); EN lives under en/ and ES under es/.
Signatures and naming come from naming.json through names.py. Run through tools.codegen.main.
"""

import json
import re
from collections.abc import Callable
from typing import Any, NotRequired, TypedDict, cast

from tools.codegen import model, names
from tools.codegen.langs._docs_cli_mcp import build_cli_mcp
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
REPO_BLOB = "https://github.com/brasil-interface/brasil-interface/blob/main"
BEHAVIOUR_URL = f"{REPO_BLOB}/spec/domains/{{d}}/rules.pt-br.md"
CASES_URL = f"{REPO_BLOB}/spec/cases/{{d}}.json"
SITE = "docs/src/content/docs"
DATA_DIR = "docs/src/data/generated"
TIER_SECONDARY = 2

INDEX_META = {
    "pt-BR": (
        "brasil-interface",
        "Valide, formate e leia documentos, Pix e boletos do Brasil em 10 linguagens e no navegador.",
    ),
    "en": (
        "brasil-interface",
        "Validate, format and parse Brazilian documents, Pix and boletos across 10 languages and the browser.",
    ),
    "es": (
        "brasil-interface",
        "Valida, formatea y lee documentos, Pix y boletos de Brasil en 10 lenguajes y en el navegador.",
    ),
}

CLI_REF_META = {
    "pt-BR": ("Referência da CLI", "Todos os comandos e flags gerados para a CLI brasili."),
    "en": ("CLI Reference", "Every generated command and flag for the brasili CLI."),
    "es": ("Referencia de la CLI", "Todos los comandos y opciones generados para la CLI brasili."),
}

MCP_REF_META = {
    "pt-BR": ("Ferramentas MCP", "Todas as ferramentas expostas por brasili mcp, anotações e funções mapeadas."),
    "en": ("MCP Tools", "Every tool exposed by brasili mcp, with annotations and mapped functions."),
    "es": ("Herramientas MCP", "Todas las herramientas expuestas por brasili mcp, anotaciones y funciones."),
}

# C-ERR-1 and C-ERR-2 meanings in all three site locales.
ERRORS = {
    "invalid_input": {
        "pt-BR": "o valor tem tipo, tamanho ou formato errado depois da normalização.",
        "en": "the value has the wrong type, is empty, or has the wrong shape after normalisation.",
        "es": "el valor tiene tipo, tamaño o formato incorrecto tras la normalización.",
    },
    "invalid_check_digit": {
        "pt-BR": "o formato está certo, mas o dígito verificador está errado.",
        "en": "the shape is right, but the check digit is wrong.",
        "es": "el formato es correcto, pero el dígito verificador no coincide.",
    },
    "invalid_argument": {
        "pt-BR": "um parâmetro que não é o valor (opção, UF, data) está errado. É erro de programação.",
        "en": "a parameter other than the value (option, UF, date) is wrong. It is a programming error.",
        "es": "un parámetro distinto del valor (opción, UF, fecha) es incorrecto. Es un error de programación.",
    },
    "unsupported": {
        "pt-BR": "o valor é bem formado, mas a biblioteca não tem regra ou dado para ele de propósito.",
        "en": "the value is well formed, but the library intentionally has no rule or data for it.",
        "es": "el valor está bien formado, pero la biblioteca no tiene regla ni datos para él de forma deliberada.",
    },
    "out_of_range": {
        "pt-BR": "valor numérico ou de data fora da faixa suportada.",
        "en": "a numeric or date value is outside the supported range.",
        "es": "valor numérico o de fecha fuera del rango admitido.",
    },
    "network": {
        "pt-BR": "a conexão falhou (DNS, TLS ou rede).",
        "en": "the connection failed (DNS, TLS or network).",
        "es": "la conexión falló (DNS, TLS o red).",
    },
    "timeout": {
        "pt-BR": "a resposta não chegou inteira dentro de `timeout`.",
        "en": "the whole reply did not arrive within `timeout`.",
        "es": "la respuesta no llegó completa dentro de `timeout`.",
    },
    "not_found": {
        "pt-BR": "a API respondeu 404.",
        "en": "the API answered 404.",
        "es": "la API respondió 404.",
    },
    "rate_limited": {
        "pt-BR": "a API respondeu 429. O erro traz `retryAfter` quando a resposta informa a espera.",
        "en": "the API answered 429. The error has `retryAfter` when the reply says how long to wait.",
        "es": "la API respondió 429. El error incluye `retryAfter` cuando la respuesta indica la espera.",
    },
    "upstream": {
        "pt-BR": "a API respondeu outro status, um redirecionamento, ou um corpo fora do formato esperado.",
        "en": "the API answered another status, a redirect, or a body outside the expected shape.",
        "es": "la API respondió otro estado, una redirección o un cuerpo fuera del formato esperado.",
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


CLIENT_KEYS = {"baseUrl", "timeout", "userAgent"}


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
    """Return the Go constructor of an option.

    A client option is in the root package. Any other is in its own package, and two functions that share its name
    each get their own.
    """
    if d.package == "apis" and option in CLIENT_KEYS:
        return f"brasilinterfaceapis.With{names.pascal(option)}"
    shared = sum(any(o.name == option for o in f.options) for f in d.functions) > 1
    return f"{names.lower(d.id)}.{names.pascal(fn.op) if shared else ''}With{names.pascal(option)}"


def java_options(d: model.Domain, fn: model.Function, keys: list[str], typ: str) -> str:
    """Return the Java builder chain.

    A network call with an option of its own uses its top-level options class, and its client options go in
    clientOptions(...) (C-NET-5).
    """
    if d.package != "apis" or all(o.name in CLIENT_KEYS for o in fn.options):
        return f"{typ}.builder()" + "".join(f".{k}(…)" for k in keys) + ".build()"
    own = [k for o, k in zip(fn.options, keys, strict=True) if o.name not in CLIENT_KEYS]
    client = [k for o, k in zip(fn.options, keys, strict=True) if o.name in CLIENT_KEYS]
    chain = f"{names.pascal(fn.op)}Options.builder()" + "".join(f".{k}(…)" for k in own)
    if client:
        chain += ".clientOptions(ClientOptions.builder()" + "".join(f".{k}(…)" for k in client) + ".build())"
    return chain + ".build()"


def option_args(lang: str, d: model.Domain, fn: model.Function) -> str:
    """Return the options argument in the language's style; each value is an ellipsis."""
    keys = [local_name(lang, o.name) for o in fn.options]
    own = f"{namespace(lang, d.id)}{SEPARATOR.get(lang, '.')}{names.pascal(fn.op)}Options"
    client_only = all(o.name in CLIENT_KEYS for o in fn.options)
    typ = "ClientOptions" if d.package == "apis" and client_only else own
    styles: dict[str, Callable[[], str]] = {
        "ts": lambda: "{ " + ", ".join(f"{k}: …" for k in keys) + " }",
        "python": lambda: ", ".join(f"{k}=…" for k in keys),
        "java": lambda: java_options(d, fn, keys, typ),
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


def _by_id(domains: list[model.Domain]) -> dict[str, list[model.Domain]]:
    """Group the halves of each domain under its id; an unsplit domain is a group of one."""
    out: dict[str, list[model.Domain]] = {}
    for d in domains:
        out.setdefault(d.id, []).append(d)
    return out


def _build_catalog(domains: list[model.Domain]) -> dict[str, Any]:
    """Serialize all domains and functions for docs/src/data/generated/catalog.json."""
    out_domains: list[dict[str, Any]] = []
    for d in domains:
        all_cases = d.own_cases()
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
                "casesUrl": CASES_URL.format(d=d.case_file),
                "functions": [_build_function_data(d, fn, all_cases) for fn in d.functions],
            }
        )
    return {"header": model.HEADER, "domains": out_domains}


def _build_sources(domains: list[model.Domain]) -> dict[str, Any]:
    """Enrich spec/catalog/sources.json with reverse links to citing rules and functions."""
    cited_by: dict[str, list[dict[str, Any]]] = {}
    for did, halves in _by_id(domains).items():
        # a split domain has one contract and one entry per package; its rules are cited once, with all functions
        fn_by_rule: dict[str, list[str]] = {}
        for fn in (fn for half in halves for fn in half.functions):
            for rid in fn.rules:
                fn_by_rule.setdefault(rid, []).append(fn.id)
        for r in halves[0].contract["rules"]:
            for s in r["sources"]:
                cited_by.setdefault(s["id"], []).append(
                    {"domain": did, "ruleId": r["id"], "fnIds": fn_by_rule.get(r["id"], [])}
                )
    enriched = [{**src, "citedBy": cited_by.get(src["id"], [])} for src in SOURCE_FILE["sources"]]
    return {"header": model.HEADER, "sources": enriched}


def _build_stats(domains: list[model.Domain]) -> dict[str, Any]:
    """Compute live, verifiable repository counts for docs pages."""
    spec_dirs = [p for p in (model.ROOT / "spec/domains").iterdir() if p.is_dir()]
    ids = _by_id(domains)  # a split domain is one domain, however many halves it has
    total_cases = sum(len(d.own_cases()) for d in domains)
    funcs = [fn for d in domains for fn in d.functions]
    srcs = SOURCE_FILE["sources"]
    evidence_files = sum(1 for p in (model.ROOT / "spec/evidence").rglob("*") if p.is_file())
    lean_files = sum(1 for _ in (model.ROOT / "proofs").rglob("*.lean"))
    lean_domains = sum(1 for did in ids if proof_path(did) is not None)
    return {
        "header": model.HEADER,
        "languages": len(LANG_SPECS) - 1,
        "domains": len(ids),
        "totalSpecDomains": len(spec_dirs),
        "pendingDomains": len(spec_dirs) - len(ids),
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


def _wrapper_mdx(meta: tuple[str, str], component: str, import_path: str, props: str, *, splash: bool = False) -> str:
    """Return a thin MDX wrapper that renders a single hand-written Astro component."""
    front = [
        "---",
        f"title: {json.dumps(meta[0], ensure_ascii=False)}",
        f"description: {json.dumps(meta[1], ensure_ascii=False)}",
    ]
    if splash:
        front.append("template: splash")
    front.append("---")
    return "\n".join(
        [
            *front,
            f"{{/* {model.HEADER} */}}",
            "",
            f'import {component} from "{import_path}";',
            "",
            f"<{component} {props} />",
            "",
        ]
    )


# locale -> (sub dir under SITE, function folder, fn import prefix, index import prefix, cli ref rel, mcp ref rel)
PAGES = {
    "pt-BR": ("", "funcoes", "../../../..", "../..", "cli/referencia.mdx", "mcp/ferramentas.mdx"),
    "en": ("en/", "functions", "../../../../..", "../../..", "cli/reference.mdx", "mcp/tools.mdx"),
    "es": ("es/", "funciones", "../../../../..", "../../..", "cli/referencia.mdx", "mcp/herramientas.mdx"),
}


def site_data(domains: list[model.Domain]) -> dict[str, str]:
    """Return the JSON data the site reads. Not committed: tools/codegen/site_data.py writes it before each build."""
    return {
        f"{DATA_DIR}/catalog.json": json.dumps(_build_catalog(domains), ensure_ascii=False, indent=2) + "\n",
        f"{DATA_DIR}/stats.json": json.dumps(_build_stats(domains), ensure_ascii=False, indent=2) + "\n",
        f"{DATA_DIR}/sources.json": json.dumps(_build_sources(domains), ensure_ascii=False, indent=2) + "\n",
        f"{DATA_DIR}/cli-mcp.json": json.dumps(build_cli_mcp(domains, CLI_COMMAND), ensure_ascii=False, indent=2)
        + "\n",
    }


def render(domains: list[model.Domain]) -> dict[str, str]:
    """Render thin MDX pages for PT-BR, EN and ES. One page per function, so areas never share a page."""
    files: dict[str, str] = {}
    for locale, (sub, folder, fn_imp, idx_imp, cli_rel, mcp_rel) in PAGES.items():
        base = f"{SITE}/{sub}"
        summary_key = "en" if locale == "en" else "pt-BR"
        for d in domains:
            for fn in d.functions:
                meta = (fn.id, fn.summary[summary_key])
                props = f'locale="{locale}" domain="{fn.domain}" op="{fn.op}"'
                files[f"{base}{folder}/{fn.domain}/{fn.op}.mdx"] = _wrapper_mdx(
                    meta, "FunctionPage", f"{fn_imp}/components/FunctionPage.astro", props
                )
        files[f"{base}index.mdx"] = _wrapper_mdx(
            INDEX_META[locale],
            "LandingPage",
            f"{idx_imp}/components/LandingPage.astro",
            f'locale="{locale}"',
            splash=True,
        )
        ref_imp = f"{idx_imp}/.." if sub else "../../.."
        files[f"{base}{cli_rel}"] = _wrapper_mdx(
            CLI_REF_META[locale],
            "CliReference",
            f"{ref_imp}/components/CliReference.astro",
            f'locale="{locale}"',
        )
        files[f"{base}{mcp_rel}"] = _wrapper_mdx(
            MCP_REF_META[locale],
            "McpReference",
            f"{ref_imp}/components/McpReference.astro",
            f'locale="{locale}"',
        )
    return files
