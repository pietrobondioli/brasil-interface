# spec/

The product contract of brasil-interface: what every function does, in every language, and why. Implementations, the Lean model and the conformance tests are built from these files.

## What to read

- **To implement a function:** [`conventions/conventions.md`](conventions/conventions.md), the domain's behaviour doc (`domains/<d>/rules.pt-br.md`, PT-BR is normative), the function's row in [`catalog/catalog.json`](catalog/catalog.json), and the domain's cases. Only functions with `"doc": "written"` may be implemented. A `pending` function is in scope but not specified, and an `uncontracted` one is specified but has no contract yet (C-PROV-6).
- **To build codegen, the Lean model or the conformance harness:** [`interface/contract-format.md`](interface/contract-format.md) and [`schema/`](schema/).
- **To see why a choice was made:** [`decisions/`](decisions/), one file per decision ([`DECISIONS.md`](DECISIONS.md) explains the layout).

## Files

| Path | What |
|---|---|
| [`VERSION`](VERSION) | Spec version (C-VER-1). `catalog.json` must carry the same `specVersion` |
| [`DECISIONS.md`](DECISIONS.md), [`decisions/`](decisions/) | Every contract choice, one file per `DEC-n`, with the rejected alternative and the reason; source gaps per area in `decisions/source-gaps/` |
| [`catalog/catalog.json`](catalog/catalog.json), [`catalog/functions/`](catalog/functions/), [`catalog/data-tables/`](catalog/data-tables/) | v1.0 scope, one file per area for functions and one per data table; `catalog.json` holds the versions, CLI and MCP: functions (API client functions included, package `apis`), data tables, CLI, MCP. Each item has a status (`ship` or `hold`) and a doc status (`written`, `uncontracted` or `pending`). `family` only groups rows for reading |
| `catalog/catalog.md` | Generated readable table, not committed: run `python3 -I spec/tools/catalog.py` |
| [`catalog/sources.json`](catalog/sources.json) | Source registry: id, issuer, tier, URL, read status |
| [`evidence/`](evidence/) | A copy of every source: the original file as fetched (HTML, PDF, JSON, CSV, ZIP, DOC), stored byte for byte, next to its extracted text (`.txt`). Secondary compilations and internal reports have no original and keep the text only. [`evidence/index.json`](evidence/index.json) gives each source id its URL, fetch date, sha256 of the fetched bytes, files and original, or marks it `missing` with the reason it could not be fetched, or `elsewhere` with a repository path. `catalog.py --check` fails when an original is missing or its hash differs. It holds no code: the Lean models live in the top-level `proofs/` project |
| [`conventions/conventions.md`](conventions/conventions.md) | Cross-cutting rules: kinds and signatures, names, errors, null and options, normalisation, modes, provenance, network, versioning, docs |
| [`conventions/naming.json`](conventions/naming.json) | Machine-readable naming and type map for 10 languages, CLI, MCP |
| [`conventions/behaviour-doc-template.md`](conventions/behaviour-doc-template.md) | Template for `domains/<d>/rules.*.md` |
| [`interface/contract-format.md`](interface/contract-format.md) | Contract format: JSON layout, check-digit descriptors, cases, oracle hooks, consumers |
| [`interface/examples/`](interface/examples/) | Descriptor examples in the contract format, validated against the schema |
| [`schema/`](schema/) | JSON Schemas for catalog, contract, cases, data tables and fixtures |
| [`domains/<d>/rules.{pt-br,en}.md`](domains/) | Behaviour docs. Line 3 of each is generated from the catalog |
| `domains/<d>/contract.json` | Machine contract of a domain's written functions: normalisation, rules with descriptors, signatures, cases. Today: cpf, cnpj, pis, renavam, voterId, cnh, ie (SP), municipality, currency, date, pixCode, boleto, bcbSgs, ibge |
| `domains/<d>/fixtures/*.json` | Recorded HTTP exchanges that network cases replay; CI never calls the network |
| `data/<name>.json` | Data tables too large for a contract (municipalities), with source, version and licence. They ship inside `core` (C-VER-3) |

## Checks (CI runs all three)

```
python3 -I spec/tools/catalog.py --check   # catalog vs docs and contracts: doc status, computed provenance, rule ids, source ids, generated text, an evidence entry per source
python3 -I spec/tools/descriptor.py        # lints descriptors, checks contract functions against the catalog, answers the cases (-v lists the rest)
python3 -I spec/tools/schemas.py           # validates JSON against the schemas (needs the jsonschema package)
```

Run `python3 -I spec/tools/catalog.py` without `--check` to regenerate `catalog.md` and the doc header lines.
