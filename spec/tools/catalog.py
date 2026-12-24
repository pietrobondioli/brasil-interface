"""Check the catalog against the behaviour docs, and write the generated parts.

The catalog is spec/catalog/catalog.json (versions, CLI commands, MCP tools) joined with one file per area,
spec/catalog/functions/<area>.json, and one per data table, spec/catalog/data-tables/<name>.json (load()).

Usage: python3 -I spec/tools/catalog.py [--check]

Writes spec/catalog/catalog.md (not committed: it joins every area) and line 3 (the catalog line) of every
behaviour doc. --check writes nothing and fails if any committed generated text is out of date.
Stdlib only.
"""

import functools
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

type Row = dict[str, Any]
type RuleRow = tuple[str, set[str], str, str, tuple[str, ...]]  # ..., citations a convention rule may not make

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "spec"
CATALOG = SPEC / "catalog/catalog.json"
FUNCTIONS = SPEC / "catalog/functions"
TABLES = SPEC / "catalog/data-tables"
SOURCES = SPEC / "catalog/sources.json"
OUT = SPEC / "catalog/catalog.md"
EVIDENCE = SPEC / "evidence"

KINDS = {
    "predicate",
    "format",
    "parse",
    "generate",
    "inspect",
    "lookup",
    "list",
    "convert",
    "calendar",
    "network",
    "build",
}
PROVENANCE = {"official", "consensus", "convention", "none", "unverified"}
SOURCE_STATUS = {"read", "cited", "unconfirmed"}
STATUS = {"ship", "hold"}
DOC = {"written", "uncontracted", "pending"}
RANK = {"read": 0, "cited": 1, "unconfirmed": 2}
DEC = re.compile(r"^DEC-\d+$")
RULE_ID = re.compile(r"`([a-zA-Z0-9]+\.R\d+)`")
RULE_ROW = re.compile(r"^\| `([a-zA-Z0-9]+)\.(R\d+)` \|(.*)\|\s*$")
FN_ROW = re.compile(r"^\| `([a-zA-Z0-9]+)\.([a-zA-Z0-9]+)` \|")
# Backticked ids that look like source ids (lower-case words joined by hyphens, with a digit or a known prefix).
SOURCE_PREFIXES = (
    "dr|res|lei|in|decreto|portaria|anatel|bcb|cnj|stf|mgi|ibge|ietf|kmee|correios|whatwg|febraban|nfe|nfse|conv|lc"
)
SOURCE_LIKE = re.compile(rf"`((?:{SOURCE_PREFIXES})-[a-z0-9-]+)`")
PENDING_WORD = {"en": "**pending**", "pt-br": "**pendente**"}
HOLD_WORD = {"en": "**hold", "pt-br": "**em espera"}
LANGS = ("pt-br", "en")
HEADER_INDEX = 2  # line 3 of a behaviour doc: the catalog line
FN_CELLS = 6  # cells in a Functions row, counting the empty ends
FAMILY_HEADER = "| Id | Kind | Pkg | Doc | Provenance | Source status | Sources | Status | brazilian-utils | Note |"
STATUS_NOTE = (
    "A **pending** doc means the behaviour is not specified yet: no signature, output shape or provenance is claimed, "
    "and the provenance reads `unverified`. Sources listed for pending items are leads, not evidence. "
    "An **uncontracted** doc specifies the function, but no contract has it yet. "
    "Only functions with a written doc may be implemented."
)


def doc_path(domain: str, lang: str) -> Path:
    """Path of a domain's behaviour doc in one language."""
    return SPEC / f"domains/{domain}/rules.{lang}.md"


def parameter_name_errors() -> list[str]:
    """Check parameter and option names in contracts and Functions tables against naming.json."""
    naming = json.loads((SPEC / "conventions/naming.json").read_text())["parameterNames"]
    refused = {w for k in ("reserved", "pythonBuiltins") for w in naming[k].split(", ")}
    found: list[tuple[Path, str, str]] = []
    for path in sorted(SPEC.glob("domains/*/contract.json")):
        c: Row = json.loads(path.read_text())
        found += [
            (path, f"{c['domain']}.{op}", x["name"])
            for op, f in c["functions"].items()
            for x in f["params"] + f.get("options", [])
        ]
    for path in sorted(SPEC.glob("domains/*/rules.*.md")):
        for line in path.read_text().splitlines():
            m = FN_ROW.match(line)
            cells = re.split(r"(?<!\\)\|", line)
            if not m or len(cells) < FN_CELLS or not cells[3].strip().startswith("`("):
                continue
            args = cells[3].split("->")[0].split("(", 1)[1].rsplit(")", 1)[0]
            names = [a.split(":")[0] for a in args.split(",")] + re.findall(r"`(\w+\??)(?=[:`])", cells[4])
            found += [(path, ".".join(m.groups()), n.strip(" ?")) for n in names]

    def snake(n: str) -> str:
        return re.sub(r"[A-Z]", lambda m: "_" + m.group().lower(), n)

    return [
        f"{p.relative_to(SPEC)}: {fn} has a parameter or option named `{n}`, "
        "a reserved word or Python builtin (naming.json parameterNames)"
        for p, fn, n in found
        if {n, snake(n)} & refused
    ]


@functools.cache
def convention_ids() -> frozenset[str]:
    """Return the C-* ids of spec/conventions/conventions.md, the bullet that opens each convention."""
    text = (SPEC / "conventions/conventions.md").read_text()
    return frozenset(re.findall(r"^- \*\*(C-[A-Z0-9-]+)\.", text, re.MULTILINE))


def load() -> Row:
    """Return the whole catalog: catalog.json with every area's functions and every data table joined in."""
    cat: Row = json.loads(CATALOG.read_text())
    cat["functions"] = [f for p in sorted(FUNCTIONS.glob("*.json")) for f in json.loads(p.read_text())]
    cat["dataTables"] = [json.loads(p.read_text()) for p in sorted(TABLES.glob("*.json"))]
    return cat


def file_errors() -> list[str]:
    """Return the area and table files whose name does not match what they hold."""
    errs = [
        f"catalog/functions/{p.name}: {f['id']} belongs in catalog/functions/{f['domain']}.json"
        for p in sorted(FUNCTIONS.glob("*.json"))
        for f in json.loads(p.read_text())
        if f["domain"] != p.stem
    ]
    errs += [
        f"catalog/data-tables/{p.name}: holds {t['id']}, so it must be named {t['id'].removeprefix('data.')}.json"
        for p in sorted(TABLES.glob("*.json"))
        if (t := json.loads(p.read_text()))["id"] != f"data.{p.stem}"
    ]
    return errs


DEC_CITE = re.compile(r"\bDEC-\d+\b")
RULE_CITE = re.compile(r"(?<![\w.])R\d+\b")  # a bare R-id is a rule of the function's own domain


@functools.cache
def decision_ids() -> frozenset[str]:
    """Return the DEC ids that have a file in spec/decisions (DEC-<n>.md, one per decision)."""
    return frozenset(p.stem for p in (SPEC / "decisions").glob("DEC-*.md"))


@functools.cache
def rule_ids(domain: str) -> frozenset[str]:
    """Return the bare R-ids (R1, R2 ...) of a domain's English rules table."""
    path = doc_path(domain, "en")
    if not path.exists():
        return frozenset()
    return frozenset(re.findall(rf"`{re.escape(domain)}\.(R\d+)`", path.read_text()))


def cite_errors(f: Row) -> list[str]:
    """Check the DEC and R ids in a function note.

    Existence only: a DEC must have a file in spec/decisions, and an R must be a rule of the function's domain.
    Whether the DEC or R fits the function is not checked.
    """
    note = f.get("note") or ""
    errs = [
        f"{f['id']}: cites {d}, which has no file in spec/decisions"
        for d in sorted(set(DEC_CITE.findall(note)))
        if d not in decision_ids()
    ]
    bad = set(RULE_CITE.findall(note)) - rule_ids(f["domain"])
    return errs + [f"{f['id']}: cites {r}, which is not a rule of {f['domain']}" for r in sorted(bad)]


@functools.cache
def function_ids() -> frozenset[str]:
    """Return the function ids of the catalog, as `domain.op`."""
    return frozenset(f["id"] for f in load()["functions"])


def outside_cites(cell: str) -> tuple[str, ...]:
    """Return the items of a convention rule's basis cell that break DEC-150.

    The whole cell must be a list of C-* ids, DEC-* ids and backticked catalog function names, separated by
    commas or semicolons. Each item is matched in full; anything else (prose, a trailing period, a source id,
    an unknown C-* or DEC-* id, an unknown function) is returned. An empty tuple means the cell is allowed.
    """
    bad: list[str] = []
    for item in (x.strip() for x in re.split(r"[,;]", cell)):
        if item in convention_ids() | decision_ids():
            continue
        if item.startswith("`") and item.endswith("`") and item[1:-1] in function_ids():
            continue
        bad.append(item or "(empty)")
    return tuple(bad)


def rule_rows(domain: str, ops: list[str], lang: str) -> list[RuleRow]:
    """Return the rule rows of one language's doc: (rule, ops, provenance, status, refused citations)."""
    rows: list[RuleRow] = []
    for line in doc_path(domain, lang).read_text().splitlines():
        m = RULE_ROW.match(line)
        if not m:
            continue
        cells = [c.strip() for c in m.group(3).split("|")]
        applies = cells[1]
        hit: set[str] = set(ops) if re.search(r"\ball\b", applies.lower()) else set()
        hit |= {o for o in ops if re.search(rf"(?<![A-Za-z]){o}(?![A-Za-z])", applies)}
        prov = cells[-2].split()[0] if cells[-2] else ""
        named = re.findall(r"\b(read|cited|unconfirmed)\b", cells[-1])  # the weakest status named in the cell counts
        status = max(named, key=RANK.__getitem__) if named else ""
        rows.append((m.group(2), hit, prov, status, outside_cites(cells[-3])))
    return rows


def computed(rows: list[RuleRow], op: str) -> tuple[str, str | None]:
    """C-PROV-1: function provenance and source status from its normative rules."""
    norm = [r for r in rows if op in r[1] and r[2] in ("official", "consensus")]
    if not norm:
        # DEC-150: a helper whose rules are all our conventions, citing no source, is `convention`.
        own = [r for r in rows if op in r[1]]
        return ("convention", None) if own and all(r[2] == "convention" and not r[4] for r in own) else ("none", None)
    prov = "official" if all(r[2] == "official" and r[3] == "read" for r in norm) else "consensus"
    status = max((r[3] for r in norm), key=lambda s: RANK.get(s, 2))
    return prov, status if status in RANK else "unconfirmed"


def header(fs: list[Row], lang: str) -> str:
    """Build the catalog line (line 3) of a domain's behaviour doc."""
    fam = fs[0]["family"]

    def item(f: Row) -> str:
        if f["status"] == "hold":
            return f"`{f['id']}` ({'hold' if lang == 'en' else 'em espera'}, {f['hold']['decision']})"
        if f["doc"] == "pending":
            return f"`{f['id']}` ({'pending' if lang == 'en' else 'pendente'})"
        gap = "" if f["doc"] == "written" else ", no contract yet" if lang == "en" else ", ainda sem contrato"
        status = f["provenance"] if f["sourceStatus"] is None else f"{f['provenance']}, {f['sourceStatus']}"
        return f"`{f['id']}` ({status}{gap})"

    items = ", ".join(item(f) for f in fs)
    if lang == "en":
        return f"> Catalog (generated, do not edit): family `{fam}` · {items}"
    return f"> Catálogo (gerado, não editar): família `{fam}` · {items}"


def shape_errors(f: Row) -> list[str]:
    """Check one function's id, enum fields and hold fields."""
    fid = f["id"]
    errs: list[str] = []
    if fid != f"{f['domain']}.{f['op']}":
        errs.append(f"{fid}: id does not match domain.op")
    for key, allowed in (("kind", KINDS), ("provenance", PROVENANCE), ("status", STATUS), ("doc", DOC)):
        if f[key] not in allowed:
            errs.append(f"{fid}: unknown {key} {f[key]}")
    if (f["status"] == "hold") != bool(f["hold"]):
        errs.append(f"{fid}: hold object must be present exactly when status is hold")
    if f["hold"] and not DEC.match(f["hold"]["decision"] or ""):
        errs.append(f"{fid}: hold decision must be a DEC id")
    errs += [
        f"{fid}: partial hold decision must be a DEC id"
        for h in f["partialHolds"]
        if not DEC.match(h.get("decision", ""))
    ]
    return errs


def status_errors(f: Row, src: set[str]) -> list[str]:
    """Check one function's sources, provenance and source status against its doc status."""
    fid = f["id"]
    errs: list[str] = []
    errs += [f"{fid}: unknown source {s}" for s in f["sources"] if s not in src]
    if f["doc"] == "pending" or f["status"] == "hold":
        if f["provenance"] != "unverified" or f["sourceStatus"] is not None:
            errs.append(f"{fid}: pending or held, so provenance must be unverified and sourceStatus null")
    elif f["sourceStatus"] not in SOURCE_STATUS | {None}:
        errs.append(f"{fid}: unknown sourceStatus")
    if f["doc"] != "pending" and f["status"] == "hold":
        errs.append(f"{fid}: a held function has its doc pending")
    return errs


def function_errors(fs: list[Row], src: set[str]) -> list[str]:
    """Check every function entry in the catalog."""
    errs: list[str] = []
    seen: set[str] = set()
    for f in fs:
        fid = f["id"]
        if fid in seen:
            errs.append(f"{fid}: duplicate id")
        seen.add(fid)
        errs += shape_errors(f)
        errs += status_errors(f, src)
        errs += cite_errors(f)
    return errs


def group_errors(cat: Row, src: set[str]) -> list[str]:
    """Check data tables, CLI commands and MCP tools."""
    errs: list[str] = []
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
            errs += [f"{x['id']}: unknown source {s}" for s in x.get("sources", []) if s not in src]
    return errs


def written_errors(written: list[Row], rows: list[RuleRow]) -> list[str]:
    """Check each written function's provenance and source status against its rule rows."""
    errs: list[str] = []
    for f in written:
        prov, status = computed(rows, f["op"])
        if prov == "none":
            cited = sorted({t for r in rows if f["op"] in r[1] and r[2] == "convention" for t in r[4]})
            if cited:
                errs.append(
                    f"{f['id']}: a convention rule cites {', '.join(cited)}. A helper's convention rules may cite only "
                    "C-* ids, DEC-* ids and function names (C-PROV-1, DEC-150). Move the citation to an official or "
                    "consensus rule, or drop it"
                )
            else:
                errs.append(f"{f['id']}: written, but no rule row names it (check the rule ids are `{f['domain']}.Rn`)")
        if (f["provenance"], f["sourceStatus"]) != (prov, status):
            errs.append(
                f"{f['id']}: catalog says {f['provenance']}/{f['sourceStatus']}, "
                f"its rules give {prov}/{status} (C-PROV-1)"
            )
    return errs


def row_errors(f: Row, row: str, lang: str) -> list[str]:
    """Check one function's row in a Functions table against its status."""
    if f["status"] == "hold" and HOLD_WORD[lang] not in row:
        return [f"{f['id']}: held, so its row in rules.{lang}.md must say {HOLD_WORD[lang]}"]
    if f["status"] == "ship" and f["doc"] == "pending" and PENDING_WORD[lang] not in row:
        return [f"{f['id']}: pending, so its row in rules.{lang}.md must say {PENDING_WORD[lang]}"]
    if f["doc"] != "pending" and (PENDING_WORD[lang] in row or HOLD_WORD[lang] in row):
        return [f"{f['id']}: written, but its row in rules.{lang}.md is marked pending or hold"]
    return []


def doc_errors(dfs: list[Row], lang: str, text: str, src: set[str], *, write: bool) -> list[str]:
    """Check one language of a domain's behaviour doc, and rewrite its catalog line when write is set."""
    d = dfs[0]["domain"]
    errs: list[str] = []
    lines = text.splitlines()
    fn_rows: dict[str, str] = {}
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
        errs += row_errors(f, row, lang)
    want = header(dfs, lang)
    if len(lines) <= HEADER_INDEX or lines[HEADER_INDEX] != want:
        if write and len(lines) > HEADER_INDEX and lines[HEADER_INDEX].startswith(">"):
            lines[HEADER_INDEX] = want
            doc_path(d, lang).write_text("\n".join(lines) + "\n")
        else:
            errs.append(f"{d}: line 3 of rules.{lang}.md is out of date: run python3 -I spec/tools/catalog.py")
    for sid in set(SOURCE_LIKE.findall(text)):
        if sid not in src:
            errs.append(f"{d}: rules.{lang}.md cites `{sid}`, which is not in sources.json")
    return errs


def domain_errors(d: str, dfs: list[Row], src: set[str], *, write: bool) -> list[str]:
    """Check one domain's behaviour docs against its functions."""
    has_doc = [doc_path(d, lang).exists() for lang in LANGS]
    written = [f for f in dfs if f["doc"] != "pending"]  # specified, with or without a contract
    if written and not all(has_doc):
        return [f"{d}: functions marked written but rules.pt-br.md and rules.en.md are not both present"]
    if not any(has_doc):
        return []
    if not all(has_doc):
        return [f"{d}: only one language of the behaviour doc exists"]
    texts = {lang: doc_path(d, lang).read_text() for lang in LANGS}
    a, b = (set(RULE_ID.findall(texts[lang])) for lang in LANGS)
    errs: list[str] = []
    if a != b:
        errs.append(f"{d}: rule ids differ between pt-br and en: {sorted(a ^ b)}")
    if not a:
        errs.append(f"{d}: no rule ids found")
    ops = [f["op"] for f in dfs]
    rows = {lang: rule_rows(d, ops, lang) for lang in LANGS}
    errs += written_errors(written, rows["en"])
    # C-DOC-1: pt-br is normative, so its provenance and source status must match the EN mirror too.
    keys = {lang: {(r[0], r[2], r[3], bool(r[4])) for r in rows[lang]} for lang in LANGS}
    if keys["pt-br"] != keys["en"]:
        diff = sorted(keys["pt-br"] ^ keys["en"])
        errs.append(f"{d}: provenance or status of rules differ between pt-br and en: {diff}")
    for lang in LANGS:
        errs += doc_errors(dfs, lang, texts[lang], src, write=write)
    return errs


def errors(cat: Row, sources: list[Row], *, write: bool) -> list[str]:
    """Check the catalog and the behaviour docs. With write set, fix the catalog line in each doc."""
    src = {s["id"] for s in sources}
    fs = cat["functions"]
    by_domain: dict[str, list[Row]] = {}
    for f in fs:
        by_domain.setdefault(f["domain"], []).append(f)
    errs = function_errors(fs, src) + group_errors(cat, src)
    for d, dfs in sorted(by_domain.items()):
        errs += domain_errors(d, dfs, src, write=write)
    return errs


def contract_errors(cat: Row) -> list[str]:
    """Check that written functions have a contract, and that each rule a contract follows has a case."""
    contracts = {
        c["domain"]: c for c in (json.loads(p.read_text()) for p in sorted(SPEC.glob("domains/*/contract.json")))
    }
    have = {f"{d}.{op}" for d, c in contracts.items() for op in c["functions"]}
    written = {f["id"] for f in cat["functions"] if f["doc"] == "written"}
    errs = [
        f"{i}: written, but no contract has it: mark it uncontracted, or write the contract"
        for i in sorted(written - have)
    ]
    errs += [f"{i}: in a contract, so its doc status must be written" for i in sorted(have - written)]
    for d, c in contracts.items():
        cased = {r for k in c["cases"] for r in k["rules"]}
        # A rule that only a held or pending function follows cannot have a case yet.
        follows = {
            f"{d}.{n}": ops
            for n, ops, _, _, _ in rule_rows(d, [f["op"] for f in cat["functions"] if f["domain"] == d], "en")
        }
        for r in c["rules"]:
            waits = follows.get(r["id"]) and not follows[r["id"]] & set(c["functions"])
            if not (r["id"] in cased or r.get("docOnly") or waits):
                errs.append(f"{r['id']}: no case cites it (contract-format.md, traceability check)")
    return errs


ORIGINAL_FORMATS = {"html", "pdf", "json", "csv", "zip", "doc"}


def original_errors(sid: str, part: Row) -> list[str]:
    """Check that a part fetched as a file has an original, present, whose bytes hash to the part's sha256."""
    original = part.get("original")
    if not original:
        return [f"evidence: {sid} {part['format']} part has no original"]
    path = EVIDENCE / original
    if not path.is_file():
        return [f"evidence: {sid} original {original} is missing"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != part["sha256"]:
        return [f"evidence: {sid} original {original} does not match its sha256"]
    return []


def entry_errors(e: Row) -> list[str]:
    """Check one evidence entry: present (files on disk), missing (with a reason) or elsewhere (a repository path)."""
    if e["status"] == "elsewhere":
        return [] if e.get("path") else [f"evidence: {e['id']} is elsewhere, so it needs a repository path"]
    if e["status"] == "missing":
        if e.get("reason") and e.get("checked"):
            return []
        return [f"evidence: {e['id']} is missing, so it needs a reason and a checked date"]
    if e["status"] != "present" or not e.get("fetched") or not e.get("parts"):
        return [f"evidence: {e['id']} must be present (fetched, parts) or missing (reason)"]
    errs: list[str] = []
    for part in e["parts"]:
        if not re.fullmatch(r"[0-9a-f]{64}", part.get("sha256", "")):
            errs.append(f"evidence: {e['id']} part has no sha256")
        errs += [f"evidence: {e['id']} file {f} does not exist" for f in part["files"] if not (EVIDENCE / f).is_file()]
        if part["format"] in ORIGINAL_FORMATS:
            errs += original_errors(e["id"], part)
    return errs


def evidence_errors(sources: list[Row]) -> list[str]:
    """Check that every source has one evidence entry, and that each entry's files exist and each original matches."""
    entries = json.loads((EVIDENCE / "index.json").read_text())["sources"]
    seen = Counter(e["id"] for e in entries)
    ids = {s["id"] for s in sources}
    errs = [f"evidence: duplicate entry {i}" for i, n in seen.items() if n > 1]
    errs += [f"evidence: {i} is not in sources.json" for i in seen if i not in ids]
    errs += [f"evidence: source {i} has no entry in spec/evidence/index.json" for i in sorted(ids - set(seen))]
    for e in entries:
        errs += entry_errors(e)
    return errs


def version_errors(cat: Row) -> list[str]:
    """Check the catalog's spec version and the enums that catalog.schema.json declares."""
    errs: list[str] = []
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


def cell(x: object) -> str:
    """Escape a value for a Markdown table cell."""
    return str(x).replace("|", "\\|").replace("\n", " ") if x is not None else ""


def status_cell(x: Row) -> str:
    """Build the status column of a catalog table."""
    if x["status"] == "hold":
        return f"**hold ({x['hold']['decision']})**"
    return "ship" + (" (doc pending)" if x.get("doc") == "pending" else "")


def render(cat: Row) -> str:
    """Build the generated catalog.md text."""
    fs = cat["functions"]
    count = Counter((f["status"], f["doc"]) for f in fs)
    summary = (
        f"Catalog {cat['catalogVersion']}, spec {cat['specVersion']}. {len(fs)} functions: "
        f"{count[('ship', 'written')]} ship with a written behaviour doc, "
        f"{count[('ship', 'uncontracted')]} ship with a doc and no contract yet, "
        f"{count[('ship', 'pending')]} ship with the doc pending, "
        f"{sum(f['status'] == 'hold' for f in fs)} on hold. "
        f"{sum(f['inBrazilianUtils'] for f in fs)} share an id with brazilian-utils. "
        f"{len(cat['dataTables'])} data tables, "
        f"{len(cat['cliCommands'])} CLI commands, {len(cat['mcpTools'])} MCP tools."
    )
    provenance = "Provenance: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(f["provenance"] for f in fs).items()))
    lines = [
        "# Catalog (generated)",
        "",
        "Generated by `spec/tools/catalog.py` from `catalog.json`, `functions/` and `data-tables/`. Do not edit.",
        "",
        summary,
        "",
        STATUS_NOTE,
        "",
        provenance + ".",
        "",
        "## Functions",
        "",
    ]
    for fam in sorted({f["family"] for f in fs}):
        lines += [f"### {fam}", "", FAMILY_HEADER, "|---|---|---|---|---|---|---|---|---|---|"]
        for f in (f for f in fs if f["family"] == fam):
            st = status_cell(f).replace(" (doc pending)", "")
            if f["partialHolds"]:
                st += f" + {len(f['partialHolds'])} partial"
            lines.append(
                f"| `{f['id']}` | {f['kind']} | {f['package']} | {f['doc']} | {f['provenance']} | "
                f"{f['sourceStatus'] or ''} | {', '.join(f['sources'])} | {st} | "
                f"{'yes' if f['inBrazilianUtils'] else 'new'} | "
                f"{cell(f['hold']['reason'] if f['hold'] else f['note'])} |"
            )
        lines.append("")
    lines += ["## Partial holds", "", "| Function | Item | Decision | Behaviour while on hold |", "|---|---|---|---|"]
    for f in fs:
        for h in f["partialHolds"]:
            lines.append(f"| `{f['id']}` | {cell(h['item'])} | {h['decision']} | {cell(h.get('behaviour'))} |")
    lines += [
        "",
        "## Data tables",
        "",
        "| Id | Table | Sources | Licence | Used by | Status |",
        "|---|---|---|---|---|---|",
    ]
    for x in cat["dataTables"]:
        st = status_cell(x) + "".join(f"; hold {h['item']} ({h['decision']})" for h in x.get("partialHolds", []))
        lines.append(
            f"| `{x['id']}` | {cell(x['table'])} | {', '.join(x['sources'])} | {cell(x['licence'])} | "
            f"{', '.join(x['usedBy'])} | {cell(st)} |"
        )
    lines += ["", "## CLI commands", "", "| Id | Command | Covers | Status |", "|---|---|---|---|"]
    lines += [
        f"| `{x['id']}` | `{cell(x['command'])}` | {cell(x['covers'])} | {status_cell(x)} |" for x in cat["cliCommands"]
    ]
    lines += ["", "## MCP tools", "", "| Id | Covers | Status |", "|---|---|---|"]
    lines += [f"| `{x['id']}` | {cell(x['covers'])} | {status_cell(x)} |" for x in cat["mcpTools"]]
    return "\n".join(lines) + "\n"


def main() -> None:
    """Run the checks and write catalog.md; with --check, still render it but write nothing."""
    check = "--check" in sys.argv
    cat = load()
    text = render(cat)
    sources = json.loads(SOURCES.read_text())["sources"]
    errs = (
        file_errors()
        + errors(cat, sources, write=not check)
        + contract_errors(cat)
        + version_errors(cat)
        + evidence_errors(sources)
        + parameter_name_errors()
    )
    if not check:
        OUT.write_text(text)
    for e in errs:
        sys.stderr.write(f"error: {e}\n")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
