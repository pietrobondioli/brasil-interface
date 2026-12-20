# Legal nature codes (`legalNature`)

> Provenance: **official** · Source status: **read** · Family: `legal-and-registries` · Catalog: `legalNature.isValid`, `legalNature.getDescription`, `legalNature.list` (behaviour doc now); `legalNature.format`, `legalNature.generate`, `legalNature.get`, `legalNature.listByCategory`, `legalNature.parse` (later phase) · Status: ship (data not yet parsed)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The CONCLA/IBGE table of legal nature codes (Tabela de Natureza Jurídica 2021). It is a list of codes, each with a description. The catalog puts its data in the package `data.classifications`, which also holds the CNAE and CBO tables. The reports we have do not contain the table: the codes and descriptions must come from the CONCLA 2021 PDF.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `concla-natureza-juridica` | Tabela de Natureza Jurídica 2021, IBGE/CONCLA | 1 | PDF `CONCLA-TNJ2021-EstruturaDetalhada.pdf` (sources-3 #37) | read | Usable: a readable official structure (395 text runs). The only source for the table. Not parsed yet. Its publication date is not in the report row (C-VER-3). |
| `dr-partd` (proposed) | Deep research, Part D, CONCLA row | 2 | `deep-research.txt` lines 1225-1240 | read | Gives "92 códigos vigentes em 5 grupos". Tier 2 count, not checked. Not used as data. Not in `sources.json`: add it. |

Not used, with the reason:

- sources-3 #35 and #36 (CONCLA pages, `correspondencias` and `natjur-estrutura/natureza-juridica-2021`): HTTP 403, Cloudflare challenge. Bot protection, not a dead link. Not bypassed.
- sources-3 #38 (`correspTNJ1995-2002-2003.xls`): fetched, not read. Covers earlier years' correspondences, not the 2021 table.
- sources-3 #39 (`correspTNJ2003(1`): malformed URL in the report. Not used.

What the sources do **not** settle: the codes, their format, the descriptions, the number of records in the 2021 PDF, and whether 2021 is the current version (open points 1 to 3, 6).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `legalNature.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `legalNature.getDescription` | lookup | `(key: string) -> Record \| none` (the record carries the description) | none | `invalid_input` for a malformed key. `none` for a well-formed code not in the table (C-NULL-1) |
| `legalNature.list` | list | `(filter?, options?) -> Record[]` | filter: none stated (open point 4) | empty list only when a filter matches nothing |
| `legalNature.format` | format | `(value: string) -> string` | none stated | Later phase |
| `legalNature.generate` | generate | `(options?) -> string` | none stated | Later phase |
| `legalNature.get` | lookup | `(key: string) -> Record \| none` | none stated | Later phase |
| `legalNature.listByCategory` | list | `(filter, options?) -> Record[]` | none stated | Later phase |
| `legalNature.parse` | parse | `(value: string) -> string` | none stated | Later phase |

Signatures of the later-phase functions are from the catalog kinds only. Their rules are not written here.

## Normalisation

- C-NORM-1 applies: codes are strings. A number passed as a code is `invalid_input` (lookup) or `false` (`isValid`) in dynamic languages.
- C-NORM-2 applies: trim leading and trailing whitespace.
- Separators, alphabet, case, length, leading zeros and the canonical form: **unconfirmed** (R7). They cannot be written until the PDF is read.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `legalNature.R1` | The table is CONCLA's Tabela de Natureza Jurídica 2021. It is the only source for codes and descriptions, for every function | all | `concla-natureza-juridica` (sources-3 #37) | official | read |
| `legalNature.R2` | The data is built from the 2021 PDF, into `data.classifications` (legal nature rows). One record per code in the PDF. No code or description is typed by hand. The data version is the PDF's publication date (C-VER-3), not yet stated | all | `concla-natureza-juridica`; catalog `data.classifications` | official | read (table not parsed) |
| `legalNature.R3` | `isValid(value)` is `true` when the value, after R6, equals a code of the table. Otherwise `false`. It never raises because of the value | isValid | `concla-natureza-juridica`; C-SIG-1 | official | read |
| `legalNature.R4` | `getDescription(key)` returns the record of a code in the table. A well-formed code that is not in the table gives `none`. An empty, non-string or malformed key gives `invalid_input` | getDescription | `concla-natureza-juridica`; C-NULL-1, C-ERR-1 | convention | read |
| `legalNature.R5` | `list()` returns every record of the table, one per code, in PDF order. An empty list is never returned for the full table. A filter, if any, is open (open point 4) | list | `concla-natureza-juridica`; C-NULL-2 | convention | read |
| `legalNature.R6` | Normalisation: the value is a string, leading and trailing whitespace are removed (C-NORM-1, C-NORM-2). Nothing else is removed until R7 is read | all | C-NORM-1, C-NORM-2 | convention | - |
| `legalNature.R7` | Code format: length, digits or letters, leading zeros, separators and case. No report we have states them | all | none | none | unconfirmed |

## Edge cases

- `""`: `isValid` false (R3). `getDescription` raises `invalid_input` (R4). Convention.
- `"  "` (spaces only): same as `""` after trim (R6). Convention.
- A code from the PDF with spaces around it: same result as the bare code (R6). Pending data.
- A well-formed code that is not in the PDF: `isValid` false, `getDescription` `none` (R3, R4, C-NULL-1). The example waits for R7.
- A number as the value in a dynamic language: `isValid` false, `getDescription` `invalid_input` (C-NORM-1).
- A code that differs only in case, if codes contain letters: decided by R7 (unconfirmed).

## Examples

No report contains a legal nature code or description. Every example that needs a real code is **pending data**: fill it from the 2021 PDF, then set the case kind to `official`. No code or description is invented here.

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `""` | isValid | false | R3 | convention | C-SIG-1 |
| `""` | getDescription | error `invalid_input` | R4 | convention | C-NULL-1 |
| no filter | list | every record of the 2021 PDF table; count from the PDF | R5 | pending data (official once the PDF is read) | `concla-natureza-juridica` |
| a code printed in the PDF | isValid | true | R3, R6 | pending data | `concla-natureza-juridica` |
| the same code with spaces around it | isValid | true | R3, R6 | pending data | `concla-natureza-juridica` |
| the same code | getDescription | the description printed in the PDF | R2, R4 | pending data | `concla-natureza-juridica` |
| a well-formed code not in the PDF | isValid | false | R3, R7 | pending data (choose after R7) | C-NULL-1 |
| a well-formed code not in the PDF | getDescription | `none` | R4, R7 | pending data (choose after R7) | C-NULL-1 |

## Open points

1. **Code format (R7).** Length, digits or letters, leading zeros, separators and case are not in any report. Read them from the PDF. Until then R3 and R4 cannot be tested for padded, lower-case or malformed keys, and every real-code example waits.
2. **Record fields.** The PDF gives codes and descriptions. Whether it also has groups, levels or parent codes, and which of these become record fields (C-NAME-5), is not stated. Pietro decides the record shape after the PDF is read.
3. **Count and data version.** The deep research says "92 códigos vigentes em 5 grupos" (Tier 2, Part D). That is a secondary count and is not checked. The PDF count wins. The data version (C-VER-3) needs the PDF's publication date, which is not in the report row.
4. **Filter on `list`.** The catalog gives `list` no filter. `listByCategory` (later phase) is the filtered one. Confirm `list` takes no filter. If it does, R5 changes.
5. **Scope of the PDF.** `sources-3` says the 2021 PDF is usable but does not say it was parsed. The other CONCLA files (35 to 39) are blocked, malformed or not needed for 2021. Do not bypass the Cloudflare challenge (sources-3 #35 records it as "Not bypassed").
6. **Version in force.** No report checked whether a later CONCLA revision replaced the 2021 table. Confirm 2021 is current before the data is released.
