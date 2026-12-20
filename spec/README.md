# spec/

The product contract of brasil-interface: what every function does, in every language, and why. Implementations, the Lean model and the conformance tests are built from these files.

| Path | What |
|---|---|
| [`DECISIONS.md`](DECISIONS.md) | Every contract choice, with the rejected alternative and the reason |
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
