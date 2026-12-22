# Legal nature codes (`legalNature`)

> Catalog (generated, do not edit): family `legal-and-registries` · `legalNature.format` (pending), `legalNature.generate` (pending), `legalNature.get` (pending), `legalNature.getDescription` (pending), `legalNature.isValid` (pending), `legalNature.list` (pending), `legalNature.listByCategory` (pending), `legalNature.parse` (pending)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The CONCLA/IBGE table of legal nature codes (Tabela de Natureza Jurídica 2021). It is a list of codes, each with a description. The catalog puts its data in the table `data.classifications`, which also holds the CNAE and CBO tables. No source we have reproduces the table: the codes and descriptions must come from the CONCLA 2021 PDF.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `concla-natureza-juridica` | Tabela de Natureza Jurídica 2021, IBGE/CONCLA | 1 | PDF `CONCLA-TNJ2021-EstruturaDetalhada.pdf` | read | Usable: a readable official structure (395 text runs). The only source for the table. Not parsed yet. Its publication date is not recorded yet (C-VER-3). |
| `dr-partd` | Secondary research compilation (Dec 2026), Part D, CONCLA entry | 2 | Part D, CONCLA entry | read | Gives "92 códigos vigentes em 5 grupos". Tier 2 count, not checked. Not used as data. |

Not used, with the reason:

- The CONCLA web pages for the correspondences and for the 2021 nature table: HTTP 403, Cloudflare challenge. Bot protection, not a dead link. Not bypassed.
- `correspTNJ1995-2002-2003.xls`: downloaded, not read. Covers earlier years' correspondences, not the 2021 table.
- `correspTNJ2003(1`: malformed URL in our source notes. Not used.

What the sources do **not** settle: the codes, their format, the descriptions, the number of records in the 2021 PDF, and whether 2021 is the current version (open points 1 to 3, 6).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `legalNature.isValid` | predicate · **pending** | `(value: string) -> bool` | none | none (returns `false`) |
| `legalNature.getDescription` | lookup · **pending** | `(key: string) -> Record \| none` (the record carries the description) | none | none: the key never raises an error. `none` for a key that is malformed or not in the table (C-NULL-1) |
| `legalNature.list` | list · **pending** | `(options?) -> list<Record>` | none (DEC-72: no generic filter; `listByCategory` filters) | never empty: the table has rows |
| `legalNature.format` | format · **pending** | `(value: string) -> string` | none stated | No behaviour doc yet |
| `legalNature.generate` | generate · **pending** | `(options?) -> string` | none stated | No behaviour doc yet |
| `legalNature.get` | lookup · **pending** | `(key: string) -> Record \| none` | none stated | No behaviour doc yet |
| `legalNature.listByCategory` | list · **pending** | `(category, options?) -> Record[]` | none stated | No behaviour doc yet |
| `legalNature.parse` | parse · **pending** | `(value: string) -> string` | none stated | No behaviour doc yet |

Signatures of the functions without a behaviour doc come from the catalog kinds only. Their rules are not written here yet.

## Normalisation

- C-NORM-1 applies: codes are strings. A number passed as a code is `none` (lookup) or `false` (`isValid`) in dynamic languages.
- C-NORM-2 applies: trim leading and trailing whitespace.
- Separators, alphabet, case, length, leading zeros and the canonical form: **unconfirmed** (R7). They cannot be written until the PDF is read.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `legalNature.R1` | The table is CONCLA's Tabela de Natureza Jurídica 2021. It is the only source for codes and descriptions, for every function | all | `concla-natureza-juridica` | official | read |
| `legalNature.R2` | The data is built from the 2021 PDF, into `data.classifications` (legal nature rows). One record per code in the PDF. No code or description is typed by hand. The data version is the PDF's publication date (C-VER-3), not yet stated | all | `concla-natureza-juridica`; catalog `data.classifications` | consensus | read (table not parsed) |
| `legalNature.R3` | `isValid(value)` is `true` when the value, after R6, equals a code of the table. Otherwise `false`. It never raises because of the value | isValid | `concla-natureza-juridica`; C-SIG-1 | official | read |
| `legalNature.R4` | `getDescription(key)` returns the record of a code in the table. A well-formed code that is not in the table gives `none`. An empty, non-string or malformed key also gives `none` | getDescription | `concla-natureza-juridica`; C-NULL-1 | convention | read |
| `legalNature.R5` | `list()` returns every record of the table, one per code, in PDF order. An empty list is never returned for the full table. No filter (DEC-72) | list | `concla-natureza-juridica`; C-NULL-2 | convention | read |
| `legalNature.R6` | Normalisation: the value is a string, leading and trailing whitespace are removed (C-NORM-1, C-NORM-2). Nothing else is removed until R7 is read | all | C-NORM-1, C-NORM-2 | convention | - |
| `legalNature.R7` | Code format: length, digits or letters, leading zeros, separators and case. No source we have states them | all | none | none | unconfirmed |

## Edge cases

- `""`: `isValid` false (R3). `getDescription` gives `none` (R4). Convention.
- `"  "` (spaces only): same as `""` after trim (R6). Convention.
- A code from the PDF with spaces around it: same result as the bare code (R6). Pending data.
- A well-formed code that is not in the PDF: `isValid` false, `getDescription` `none` (R3, R4, C-NULL-1). The example waits for R7.
- A number as the value in a dynamic language: `isValid` false, `getDescription` `none` (C-NORM-1, C-NULL-1).
- A code that differs only in case, if codes contain letters: decided by R7 (unconfirmed).

## Examples

No source we have contains a legal nature code or description. Every example that needs a real code is **pending data**: fill it from the 2021 PDF, then set the case kind to `official`. No code or description is invented here.

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `""` | isValid | false | R3 | convention | C-SIG-1 |
| `""` | getDescription | `none` | R4 | convention | C-NULL-1 |
| no filter | list | every record of the 2021 PDF table; count from the PDF | R5 | pending data (official once the PDF is read) | `concla-natureza-juridica` |
| a code printed in the PDF | isValid | true | R3, R6 | pending data | `concla-natureza-juridica` |
| the same code with spaces around it | isValid | true | R3, R6 | pending data | `concla-natureza-juridica` |
| the same code | getDescription | the description printed in the PDF | R2, R4 | pending data | `concla-natureza-juridica` |
| a well-formed code not in the PDF | isValid | false | R3, R7 | pending data (choose after R7) | C-NULL-1 |
| a well-formed code not in the PDF | getDescription | `none` | R4, R7 | pending data (choose after R7) | C-NULL-1 |

## Open points

1. **Code format (R7).** Open: what are the length, the digits or letters, the leading zeros, the separators and the case of a code? No source we have states them. Read them from the PDF. Until then R3 and R4 cannot be tested for padded, lower-case or malformed keys, and every real-code example waits.
2. **Record fields.** Open: does the PDF also give groups, levels or parent codes, and which of them become record fields (C-NAME-5)? Decide after the PDF is read.
3. **Count and data version.** The secondary compilation says "92 códigos vigentes em 5 grupos" (Tier 2, Part D). That count is not checked, so the PDF count wins. Open: what is the data version (C-VER-3)? It needs the PDF's publication date, which is not recorded yet.
4. **Filter on `list`.** Settled: `list` takes no filter; `listByCategory` is the filtered one (DEC-72).
5. **Scope of the PDF.** Open: has the 2021 PDF been parsed into data? It is usable, but no data has been read from it yet. The other CONCLA files listed above are blocked, malformed or not needed for 2021.
6. **Version in force.** Open: is 2021 the current CONCLA revision? No source we have checks whether a later revision replaced it. Confirm before the data is released.
7. **Code format, seen in the PDF text (R7).** The PDF text prints each code as three digits, a hyphen and one more digit, for example `101-5 - Órgão Público do Poder Executivo Federal`. The last digit looks like a check digit. No source we have says what the canonical form is or how that digit is computed. This blocks every legalNature function, so no contract is written yet.
