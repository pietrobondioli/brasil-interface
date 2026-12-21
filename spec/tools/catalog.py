#!/usr/bin/env python3
"""Check spec/catalog/catalog.json against the behaviour docs, and write the generated parts.

Usage: python3 -I spec/tools/catalog.py [--check]

Writes spec/catalog/catalog.md and line 3 (the catalog line) of every behaviour doc.
--check writes nothing and fails if any generated text is out of date.
Stdlib only.
"""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "spec"
CATALOG = SPEC / "catalog/catalog.json"
SOURCES = SPEC / "catalog/sources.json"
OUT = SPEC / "catalog/catalog.md"
EVIDENCE = SPEC / "evidence"

KINDS = {"predicate", "format", "parse", "generate", "inspect", "lookup", "list", "convert", "calendar", "network", "build"}
PROVENANCE = {"official", "consensus", "none", "unverified"}
SOURCE_STATUS = {"read", "cited", "unconfirmed"}
STATUS = {"ship", "hold"}
DOC = {"written", "uncontracted", "pending"}
RANK = {"read": 0, "cited": 1, "unconfirmed": 2}
DEC = re.compile(r"^DEC-\d+$")
RULE_ID = re.compile(r"`([a-zA-Z0-9]+\.R\d+)`")
RULE_ROW = re.compile(r"^\| `([a-zA-Z0-9]+)\.(R\d+)` \|(.*)\|\s*$")
FN_ROW = re.compile(r"^\| `([a-zA-Z0-9]+)\.([a-zA-Z0-9]+)` \|")
# Backticked ids that look like source ids (lower-case words joined by hyphens, with a digit or a known prefix).
SOURCE_LIKE = re.compile(r"`((?:dr|res|lei|in|decreto|portaria|anatel|bcb|cnj|stf|mgi|ibge|ietf|kmee|correios|whatwg|febraban|nfe|nfse|conv|lc)-[a-z0-9-]+)`")
PENDING_WORD = {"en": "**pending**", "pt-br": "**pendente**"}
HOLD_WORD = {"en": "**hold", "pt-br": "**em espera"}
LANGS = ("pt-br", "en")


def doc_path(domain, lang):
    return SPEC / f"domains/{domain}/rules.{lang}.md"


def parameter_name_errors():
    """Parameter and option names in contracts and in the docs' Functions tables against naming.json `parameterNames`."""
    naming = json.loads((SPEC / "conventions/naming.json").read_text())["parameterNames"]
    refused = {w for k in ("reserved", "pythonBuiltins") for w in naming[k].split(", ")}
    found = []
    for path in sorted(SPEC.glob("domains/*/contract.json")):
        c = json.loads(path.read_text())
        found += [(path, f"{c['domain']}.{op}", x["name"]) for op, f in c["functions"].items() for x in f["params"] + f.get("options", [])]
    for path in sorted(SPEC.glob("domains/*/rules.*.md")):
        for line in path.read_text().splitlines():
            m = FN_ROW.match(line)
            cells = re.split(r"(?<!\\)\|", line)
            if not m or len(cells) < 6 or not cells[3].strip().startswith("`("):
                continue
            args = cells[3].split("->")[0].split("(", 1)[1].rsplit(")", 1)[0]
            names = [a.split(":")[0] for a in args.split(",")] + re.findall(r"`(\w+\??)(?=[:`])", cells[4])
            found += [(path, ".".join(m.groups()), n.strip(" ?")) for n in names]
    snake = lambda n: re.sub(r"[A-Z]", lambda m: "_" + m.group().lower(), n)
    return [f"{p.relative_to(SPEC)}: {fn} has a parameter or option named `{n}`, a reserved word or Python builtin (naming.json parameterNames)"
            for p, fn, n in found if {n, snake(n)} & refused]


def rule_rows(domain, ops):
    """Rule rows of the EN doc: (rule, ops it applies to, provenance, status)."""
    rows = []
    for line in doc_path(domain, "en").read_text().splitlines():
        m = RULE_ROW.match(line)
        if not m:
            continue
        cells = [c.strip() for c in m.group(3).split("|")]
        applies = cells[1]
        hit = set(ops) if re.search(r"\ball\b", applies.lower()) else set()
        hit |= {o for o in ops if re.search(rf"(?<![A-Za-z]){o}(?![A-Za-z])", applies)}
        prov = cells[-2].split()[0] if cells[-2] else ""
        named = re.findall(r"\b(read|cited|unconfirmed)\b", cells[-1])  # the weakest status named in the cell counts
        status = max(named, key=RANK.get) if named else ""
        rows.append((m.group(2), hit, prov, status))
    return rows


def computed(rows, op):
    """C-PROV-1: function provenance and source status from its normative rules."""
    norm = [r for r in rows if op in r[1] and r[2] in ("official", "consensus")]
    if not norm:
        return "none", None
    prov = "official" if all(r[2] == "official" and r[3] == "read" for r in norm) else "consensus"
    status = max((r[3] for r in norm), key=lambda s: RANK.get(s, 2))
    return prov, status if status in RANK else "unconfirmed"


def header(domain, fs, lang):
    fam = fs[0]["family"]
    def item(f):
        if f["status"] == "hold":
            return f"`{f['id']}` ({'hold' if lang == 'en' else 'em espera'}, {f['hold']['decision']})"
        if f["doc"] == "pending":
            return f"`{f['id']}` ({'pending' if lang == 'en' else 'pendente'})"
        gap = "" if f["doc"] == "written" else ", no contract yet" if lang == "en" else ", ainda sem contrato"
        return f"`{f['id']}` ({f['provenance']}, {f['sourceStatus']}{gap})"
    items = ", ".join(item(f) for f in fs)
    if lang == "en":
        return f"> Catalog (generated, do not edit): family `{fam}` · {items}"
    return f"> Catálogo (gerado, não editar): família `{fam}` · {items}"


def errors(cat, sources, write):
    errs = []
    src = {s["id"] for s in sources}
    fs = cat["functions"]
    by_domain = {}
    for f in fs:
        by_domain.setdefault(f["domain"], []).append(f)
    seen = set()
    for f in fs:
        fid = f["id"]
        if fid in seen:
            errs.append(f"{fid}: duplicate id")
        seen.add(fid)
        if fid != f"{f['domain']}.{f['op']}":
            errs.append(f"{fid}: id does not match domain.op")
        for key, allowed in (("kind", KINDS), ("provenance", PROVENANCE), ("status", STATUS), ("doc", DOC)):
            if f[key] not in allowed:
                errs.append(f"{fid}: unknown {key} {f[key]}")
        if (f["status"] == "hold") != bool(f["hold"]):
            errs.append(f"{fid}: hold object must be present exactly when status is hold")
        if f["hold"] and not DEC.match(f["hold"]["decision"] or ""):
            errs.append(f"{fid}: hold decision must be a DEC id")
        for h in f["partialHolds"]:
            if not DEC.match(h.get("decision", "")):
                errs.append(f"{fid}: partial hold decision must be a DEC id")
        for s in f["sources"]:
            if s not in src:
                errs.append(f"{fid}: unknown source {s}")
        if f["doc"] == "pending" or f["status"] == "hold":
            if f["provenance"] != "unverified" or f["sourceStatus"] is not None:
                errs.append(f"{fid}: pending or held, so provenance must be unverified and sourceStatus null")
        elif f["sourceStatus"] not in SOURCE_STATUS | {None}:
            errs.append(f"{fid}: unknown sourceStatus")
        if f["doc"] != "pending" and f["status"] == "hold":
            errs.append(f"{fid}: a held function has its doc pending")
    for group in ("dataTables", "cliCommands", "mcpTools"):
        for x in cat[group]:
            if x["status"] not in STATUS or x.get("doc") not in DOC:
                errs.append(f"{x['id']}: bad status or doc")
            if (x["status"] == "hold") != bool(x["hold"]):
                errs.append(f"{x['id']}: hold object must be present exactly when status is hold")
            if x["hold"] and not DEC.match(x["hold"]["decision"] or ""):
                errs.append(f"{x['id']}: hold decision must be a DEC id")
            if x["doc"] == "pending" and x["provenance"] != "unverified":
                errs.append(f"{x['id']}: pending, so provenance must be unverified")
            for s in x.get("sources", []):
                if s not in src:
                    errs.append(f"{x['id']}: unknown source {s}")

    for d, dfs in sorted(by_domain.items()):
        has_doc = [doc_path(d, l).exists() for l in LANGS]
        written = [f for f in dfs if f["doc"] != "pending"]  # specified, with or without a contract
        if written and not all(has_doc):
            errs.append(f"{d}: functions marked written but rules.pt-br.md and rules.en.md are not both present")
            continue
        if not any(has_doc):
            continue
        if not all(has_doc):
            errs.append(f"{d}: only one language of the behaviour doc exists")
            continue
        texts = {l: doc_path(d, l).read_text() for l in LANGS}
        a, b = (set(RULE_ID.findall(texts[l])) for l in LANGS)
        if a != b:
            errs.append(f"{d}: rule ids differ between pt-br and en: {sorted(a ^ b)}")
        if not a:
            errs.append(f"{d}: no rule ids found")
        rows = rule_rows(d, [f["op"] for f in dfs])
        for f in written:
            prov, status = computed(rows, f["op"])
            if prov == "none":
                errs.append(f"{f['id']}: written, but no official or consensus rule row names it (check the rule ids are `{d}.Rn`)")
            if (f["provenance"], f["sourceStatus"]) != (prov, status):
                errs.append(f"{f['id']}: catalog says {f['provenance']}/{f['sourceStatus']}, its rules give {prov}/{status} (C-PROV-1)")
        for lang in LANGS:
            lines = texts[lang].splitlines()
            fn_rows = {}
            for line in lines:
                m = FN_ROW.match(line)
                if m and m.group(1) == d and m.group(2) not in fn_rows:
                    fn_rows[m.group(2)] = line
            for f in dfs:
                row = fn_rows.get(f["op"])
                if row is None:
                    if f["doc"] != "pending":
                        errs.append(f"{f['id']}: written, but no row in the Functions table of rules.{lang}.md")
                    continue
                if f["status"] == "hold" and HOLD_WORD[lang] not in row:
                    errs.append(f"{f['id']}: held, so its row in rules.{lang}.md must say {HOLD_WORD[lang]}")
                elif f["status"] == "ship" and f["doc"] == "pending" and PENDING_WORD[lang] not in row:
                    errs.append(f"{f['id']}: pending, so its row in rules.{lang}.md must say {PENDING_WORD[lang]}")
                elif f["doc"] != "pending" and (PENDING_WORD[lang] in row or HOLD_WORD[lang] in row):
                    errs.append(f"{f['id']}: written, but its row in rules.{lang}.md is marked pending or hold")
            want = header(d, dfs, lang)
            if len(lines) < 3 or lines[2] != want:
                if write and len(lines) >= 3 and lines[2].startswith(">"):
                    lines[2] = want
                    doc_path(d, lang).write_text("\n".join(lines) + "\n")
                else:
                    errs.append(f"{d}: line 3 of rules.{lang}.md is out of date: run python3 -I spec/tools/catalog.py")
            for sid in set(SOURCE_LIKE.findall(texts[lang])):
                if sid not in src:
                    errs.append(f"{d}: rules.{lang}.md cites `{sid}`, which is not in sources.json")
    return errs


def contract_errors(cat):
    """A written function has a contract entry, no other function has one, and every rule that a contract function follows has a case."""
    contracts = {c["domain"]: c for c in (json.loads(p.read_text()) for p in sorted(SPEC.glob("domains/*/contract.json")))}
    have = {f"{d}.{op}" for d, c in contracts.items() for op in c["functions"]}
    written = {f["id"] for f in cat["functions"] if f["doc"] == "written"}
    errs = [f"{i}: written, but no contract has it: mark it uncontracted, or write the contract" for i in sorted(written - have)]
    errs += [f"{i}: in a contract, so its doc status must be written" for i in sorted(have - written)]
    for d, c in contracts.items():
        cased = {r for k in c["cases"] for r in k["rules"]}
        # A rule that only a held or pending function follows cannot have a case yet.
        follows = {f"{d}.{n}": ops for n, ops, _, _ in rule_rows(d, [f["op"] for f in cat["functions"] if f["domain"] == d])}
        for r in c["rules"]:
            waits = follows.get(r["id"]) and not follows[r["id"]] & set(c["functions"])
            if not (r["id"] in cased or r.get("docOnly") or waits):
                errs.append(f"{r['id']}: no case cites it (contract-format.md, traceability check)")
    return errs


ORIGINAL_FORMATS = {"html", "pdf", "json", "csv", "zip", "doc"}


def evidence_errors(sources):
    """Every source has one evidence entry: present (files on disk), missing (with a reason) or elsewhere (a repository path, for code such as the Lean models).
    A part fetched as a file has an original, byte for byte, whose sha256 is the part's."""
    errs = []
    entries = json.loads((EVIDENCE / "index.json").read_text())["sources"]
    seen = Counter(e["id"] for e in entries)
    ids = {s["id"] for s in sources}
    errs += [f"evidence: duplicate entry {i}" for i, n in seen.items() if n > 1]
    errs += [f"evidence: {i} is not in sources.json" for i in seen if i not in ids]
    errs += [f"evidence: source {i} has no entry in spec/evidence/index.json" for i in sorted(ids - set(seen))]
    for e in entries:
        if e["status"] == "elsewhere":
            if not e.get("path"):
                errs.append(f"evidence: {e['id']} is elsewhere, so it needs a repository path")
            continue
        if e["status"] == "missing":
            if not e.get("reason") or not e.get("checked"):
                errs.append(f"evidence: {e['id']} is missing, so it needs a reason and a checked date")
            continue
        if e["status"] != "present" or not e.get("fetched") or not e.get("parts"):
            errs.append(f"evidence: {e['id']} must be present (fetched, parts) or missing (reason)")
            continue
        for part in e["parts"]:
            if not re.fullmatch(r"[0-9a-f]{64}", part.get("sha256", "")):
                errs.append(f"evidence: {e['id']} part has no sha256")
            for f in part["files"]:
                if not (EVIDENCE / f).is_file():
                    errs.append(f"evidence: {e['id']} file {f} does not exist")
            if part["format"] not in ORIGINAL_FORMATS:
                continue
            original = part.get("original")
            if not original:
                errs.append(f"evidence: {e['id']} {part['format']} part has no original")
            elif not (EVIDENCE / original).is_file():
                errs.append(f"evidence: {e['id']} original {original} is missing")
            elif hashlib.sha256((EVIDENCE / original).read_bytes()).hexdigest() != part["sha256"]:
                errs.append(f"evidence: {e['id']} original {original} does not match its sha256")
    return errs


def version_errors(cat):
    errs = []
    version = (SPEC / "VERSION").read_text().strip()
    if cat["specVersion"] != version:
        errs.append(f"catalog specVersion {cat['specVersion']} differs from spec/VERSION {version}")
    schemas = {p.name: json.loads(p.read_text()) for p in (SPEC / "schema").glob("*.json")}
    cs = schemas["catalog.schema.json"]["$defs"]
    for name, want in (("kind", KINDS), ("provenance", PROVENANCE), ("doc", DOC)):
        got = set(cs[name]["enum"])
        if got != want:
            errs.append(f"catalog.schema.json {name} enum {sorted(got)} differs from catalog.py {sorted(want)}")
    return errs


def cell(x):
    return str(x).replace("|", "\\|").replace("\n", " ") if x is not None else ""


def status_cell(x):
    if x["status"] == "hold":
        return f"**hold ({x['hold']['decision']})**"
    return "ship" + (" (doc pending)" if x.get("doc") == "pending" else "")


def render(cat):
    fs = cat["functions"]
    count = Counter((f["status"], f["doc"]) for f in fs)
    lines = [
        "# Catalog (generated)",
        "",
        "Generated by `spec/tools/catalog.py` from `catalog.json`. Do not edit by hand.",
        "",
        f"Catalog {cat['catalogVersion']}, spec {cat['specVersion']}. {len(fs)} functions: "
        f"{count[('ship', 'written')]} ship with a written behaviour doc, {count[('ship', 'uncontracted')]} ship with a doc and no contract yet, "
        f"{count[('ship', 'pending')]} ship with the doc pending, "
        f"{sum(f['status'] == 'hold' for f in fs)} on hold. {sum(f['inBrazilianUtils'] for f in fs)} share an id with brazilian-utils. "
        f"{len(cat['dataTables'])} data tables, "
        f"{len(cat['cliCommands'])} CLI commands, {len(cat['mcpTools'])} MCP tools.",
        "",
        "A **pending** doc means the behaviour is not specified yet: no signature, output shape or provenance is claimed, "
        "and the provenance reads `unverified`. Sources listed for pending items are leads, not evidence. "
        "An **uncontracted** doc specifies the function, but no contract has it yet. "
        "Only functions with a written doc may be implemented.",
        "",
        "Provenance: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(f["provenance"] for f in fs).items())) + ".",
        "",
        "## Functions",
        "",
    ]
    for fam in sorted({f["family"] for f in fs}):
        lines += [f"### {fam}", "", "| Id | Kind | Pkg | Doc | Provenance | Source status | Sources | Status | brazilian-utils | Note |",
                  "|---|---|---|---|---|---|---|---|---|---|"]
        for f in (f for f in fs if f["family"] == fam):
            st = status_cell(f).replace(" (doc pending)", "")
            if f["partialHolds"]:
                st += f" + {len(f['partialHolds'])} partial"
            lines.append(
                f"| `{f['id']}` | {f['kind']} | {f['package']} | {f['doc']} | {f['provenance']} | {f['sourceStatus'] or ''} | "
                f"{', '.join(f['sources'])} | {st} | {'yes' if f['inBrazilianUtils'] else 'new'} | "
                f"{cell(f['hold']['reason'] if f['hold'] else f['note'])} |"
            )
        lines.append("")
    lines += ["## Partial holds", "", "| Function | Item | Decision | Behaviour while on hold |", "|---|---|---|---|"]
    for f in fs:
        for h in f["partialHolds"]:
            lines.append(f"| `{f['id']}` | {cell(h['item'])} | {h['decision']} | {cell(h.get('behaviour'))} |")
    lines += ["", "## Data tables", "", "| Id | Table | Sources | Licence | Used by | Status |", "|---|---|---|---|---|---|"]
    for x in cat["dataTables"]:
        st = status_cell(x) + "".join(f"; hold {h['item']} ({h['decision']})" for h in x.get("partialHolds", []))
        lines.append(f"| `{x['id']}` | {cell(x['table'])} | {', '.join(x['sources'])} | {cell(x['licence'])} | {', '.join(x['usedBy'])} | {cell(st)} |")
    lines += ["", "## CLI commands", "", "| Id | Command | Covers | Status |", "|---|---|---|---|"]
    lines += [f"| `{x['id']}` | `{cell(x['command'])}` | {cell(x['covers'])} | {status_cell(x)} |" for x in cat["cliCommands"]]
    lines += ["", "## MCP tools", "", "| Id | Covers | Status |", "|---|---|---|"]
    lines += [f"| `{x['id']}` | {cell(x['covers'])} | {status_cell(x)} |" for x in cat["mcpTools"]]
    return "\n".join(lines) + "\n"


def main():
    check = "--check" in sys.argv
    cat = json.loads(CATALOG.read_text())
    sources = json.loads(SOURCES.read_text())["sources"]
    errs = errors(cat, sources, write=not check) + contract_errors(cat) + version_errors(cat) + evidence_errors(sources) + parameter_name_errors()
    md = render(cat)
    if check:
        if not OUT.exists() or OUT.read_text() != md:
            errs.append("catalog.md is out of date: run python3 -I spec/tools/catalog.py")
    else:
        OUT.write_text(md)
    for e in errs:
        print(f"error: {e}", file=sys.stderr)
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
