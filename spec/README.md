# spec/ (v2, Phase 2 draft)

New spec for the v2 rebuild. v1 code in `packages/` is reference only and stays until the Phase 3 clean-slate commit.

| Path | What |
|---|---|
| [`DECISIONS.md`](DECISIONS.md) | Every contract choice for Pietro's review, with the rejected alternative |
| [`catalog/catalog.json`](catalog/catalog.json) | v1.0 scope: functions, data packages, API ops, CLI, MCP (source of truth) |
| [`catalog/catalog.md`](catalog/catalog.md) | Generated readable table (`python3 -I spec/tools/catalog.py`) |
| [`catalog/sources.json`](catalog/sources.json) | Source registry: id, issuer, tier, URL, read status |
| [`conventions/conventions.md`](conventions/conventions.md) | Cross-cutting conventions (names, errors, null/options, normalisation, modes, provenance, versioning, docs) |
| [`conventions/naming.json`](conventions/naming.json) | Machine-readable naming map for 10 languages, CLI, MCP |
| [`conventions/behaviour-doc-template.md`](conventions/behaviour-doc-template.md) | Template for `domains/<d>/rules.*.md` |
| [`interface/contract-format.md`](interface/contract-format.md) | Shared interface contract: JSON spec format, rule descriptors, cases, oracle hooks, consumers |
| [`schema/`](schema/) | JSON Schemas for catalog, contract and cases |
| [`domains/<d>/rules.{pt-br,en}.md`](domains/) | Behaviour docs (PT-BR normative) |

Check: `python3 -I spec/tools/catalog.py --check` (catalog consistency, generated table up to date, behaviour docs present with matching rule ids).
