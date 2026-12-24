# Legal nature (`legalNature`)

> Catalog (generated, do not edit): family `legal-and-registries` · `legalNature.format` (consensus, read), `legalNature.generate` (consensus, read), `legalNature.get` (consensus, read), `legalNature.getDescription` (consensus, read), `legalNature.isValid` (consensus, read), `legalNature.list` (consensus, read), `legalNature.listByCategory` (consensus, read), `legalNature.parse` (consensus, read)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

The legal nature code (natureza jurídica) says what kind of entity a company or organisation is. IBGE and CONCLA publish the Tabela de Natureza Jurídica 2021 (TNJ 2021): 92 codes in five categories. Each code is printed as three digits, a hyphen and the last printed digit, for example `206-2` (Sociedade Empresária Limitada). The canonical form is the four digits, `2062`.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `concla-natureza-juridica` | IBGE/CONCLA, Tabela de Natureza Jurídica 2021, estrutura detalhada | 1 | p. 1-2: codes and names | read | Read from the PDF text layer. Creation date in the PDF metadata: 2022-05-24. The text gives no formula for the last digit |
| `dr-partd` | Secondary research compilation (Dec 2026), Part D, CONCLA entry | 2 | Part D, CONCLA entry | read | Says "92 códigos vigentes em 5 grupos". Our count of the PDF is also 92. Not used as data |

Data: licence not stated in the archived copy (DEC-133). Version: TNJ 2021. dataVersion: 2022-05-24, the PDF creation date (DEC-221). Fetched 2026-12-20.

What the source does not settle: the formula for the last printed digit (DEC-119), and any later edition of the table.

Not used, with the reason:

- The CONCLA web pages for the correspondences and for the 2021 nature table: HTTP 403, Cloudflare challenge. Bot protection, not a dead link. Not bypassed.
- `correspTNJ1995-2002-2003.xls`: downloaded, not read. It covers earlier years' correspondences, not the 2021 table.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `legalNature.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `legalNature.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `legalNature.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `legalNature.generate` | generate | `() -> string` | none | none |
| `legalNature.get` | lookup | `(value: string) -> record or none` | none | none (C-NULL-1) |
| `legalNature.getDescription` | lookup | `(value: string) -> string or none` | none | none (C-NULL-1) |
| `legalNature.list` | list | `() -> list of record` | none | none |
| `legalNature.listByCategory` | list | `(category: string) -> list of record` | none | `invalid_argument` for a category other than 1 to 5 |

A record is `{code, description, category}`: the canonical four-digit code, the name as printed, and the first digit.

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4 and C-NORM-7 apply.
- Separators (C-NORM-3): the hyphen and the ASCII space, at any position (DEC-119). Any other character is invalid.
- Canonical form (C-NORM-6): four ASCII digits, for example `2062`.
- Display mask (`format`): `NNN-D`, for example `206-2`, as the TNJ prints it.
- Case: not applicable.

## Rules
Rule R7 is retired. It asked for the code format, which the TNJ answers: four digits, printed with a hyphen (R8). The current rules are R1 to R6 and R8 to R14.


| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `legalNature.R1` | The table is CONCLA's Tabela de Natureza Jurídica 2021. It is the only source for codes and descriptions, for every function | all | `concla-natureza-juridica` | official | read |
| `legalNature.R2` | The data comes from the 2021 PDF, in the table `data.legalNature` (`spec/data/legalNature.json`), one record per printed code. No code or name is typed by hand. The data version is the PDF's creation date, 2022-05-24 (C-VER-3, DEC-221) | all | `concla-natureza-juridica`; `data.legalNature` (DEC-220, DEC-229) | consensus | read |
| `legalNature.R3` | `isValid(value)` is `true` when the value, after R6 and R8, is one of the 92 codes of the table (R9). Otherwise it is `false`. It never raises because of the value | isValid | `concla-natureza-juridica`; C-SIG-1 | official | read |
| `legalNature.R4` | `getDescription(key)` returns the name of a code in the table. A well-formed code that is not in the table gives `none`. An empty, non-text or malformed key also gives `none` (C-NULL-1) | getDescription | `concla-natureza-juridica`; C-NULL-1 | convention | read |
| `legalNature.R5` | `list()` returns the 92 records of the table, one per code, in ascending code order (R14). An empty list is never returned for the full table. No filter (DEC-72) | list | `concla-natureza-juridica`; C-NULL-2 | convention | read |
| `legalNature.R6` | Normalisation. First, a value that is not text is not a value (C-NORM-1) and falls under R8. Text of more than 256 code points, counted before trim, is refused by R8 before any other work (C-NORM-8, DEC-223). Then the leading and trailing whitespace is removed (C-NORM-2). Nothing else is removed until R8 applies | all | C-NORM-1, C-NORM-2, C-NORM-8 | convention | - |
| `legalNature.R8` | After normalisation the code has four ASCII digits. The separators are the hyphen and the ASCII space, at any position, and are removed (C-NORM-3, DEC-119). The TNJ prints each code as three digits, a hyphen and one last digit. Any other character makes the value invalid (DEC-225) | all | `concla-natureza-juridica`, p. 1-2; C-NORM-3 | official | read |
| `legalNature.R9` | A code is valid when it is one of the 92 codes printed in the TNJ, with the last digit as printed. Any other four digits are not valid | isValid, get, getDescription, generate, list, listByCategory | `concla-natureza-juridica`, p. 1-2 | official | read |
| `legalNature.R10` | The first digit is the category: 1 Administração Pública; 2 Entidades Empresariais; 3 Entidades sem Fins Lucrativos; 4 Pessoas Físicas; 5 Organizações Internacionais e Outras Instituições Extraterritoriais. The category loses leading and trailing whitespace first (trim, C-NORM-2, R6), with no 256 code point cap, so `" 1"` is valid. A category that is not one of these five digits, or is not text, raises `invalid_argument` with field `category` (DEC-224, DEC-226) | listByCategory | `concla-natureza-juridica`, p. 1-2 (the five headings); `data.categories` | official | read |
| `legalNature.R11` | No formula for the last digit is applied. None is in the archived text, so membership in R9 decides (DEC-119) | isValid | DEC-119 | convention | n/a |
| `legalNature.R12` | `format` returns `NNN-D` for a value that satisfies R6 and R8. `parse` returns the four digits. Neither looks at the table (C-SIG-2) | format, parse | C-SIG-2, C-SIG-3 | convention | n/a |
| `legalNature.R13` | `generate` returns one of the 92 codes of the table, in the 4-digit canonical form. So `isValid` of its output is true (R9, DEC-228) | generate | R9 | convention | n/a |
| `legalNature.R14` | Lists are sorted by code, ascending (C-NULL-2) | list, listByCategory | C-NULL-2 | convention | n/a |

## Edge cases

- `""` and `"   "`: `isValid` is `false`. `format` and `parse` raise `invalid_input` (R8).
- `"206-2"`: valid. The hyphen is a separator (C-NORM-3). `format` gives `206-2`; `parse` gives `2062`.
- `"20 62"` and `"2062 "`: valid. The space is a separator at any position.
- `"206/2"`: invalid. A slash is not a separator.
- `"2063"`: `isValid` is `false`. It is not a row of the TNJ (R9).
- `"1014"`: `false`, not a row. `"1015"`: valid, printed `101-5`.
- `"206"` and `"20620"`: invalid for `format` and `parse` (R8). `isValid` is `false`.
- Full-width digits (`２０６２`): invalid (C-NORM-4).
- `listByCategory("6")` and `listByCategory("")`: `invalid_argument` (DEC-120, DEC-50).
- A value over 256 characters: `isValid` is `false` before any other work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `206-2` | isValid | true | R8, R9 | official | `concla-natureza-juridica`, p. 1 |
| `2062` | getDescription | `Sociedade Empresária Limitada` | R9 | official | `concla-natureza-juridica`, p. 1 |
| `1015` | get | record with code `1015`, category `1`, the name `Órgão Público do Poder Executivo Federal` | R9 | official | `concla-natureza-juridica`, p. 1 |
| `2063` | isValid | false | R9 | derived | not a row of the TNJ |
| `2062` | format | `206-2` | R12 | derived | canonical form to display mask |
| `5` | listByCategory | three records: `5010`, `5029`, `5037` | R10, R14 | official | `concla-natureza-juridica`, p. 2 |
| `generate()` | isValid of the output | true | R13 | convention | property: `isValid(generate())` is always `true` |

Property (C-SIG-3): for every `x` where `parse(x)` succeeds, `parse(format(x)) == parse(x)` and `isValid(format(x)) == isValid(x)`.

## Open points

1. **Last digit.** R11: the TNJ prints the digit but gives no formula or name. Until a source gives one, `isValid` checks membership only (DEC-119).
2. **Edition.** Only the 2021 edition is archived. Later editions are not checked (DEC-132).
3. **Category argument.** `listByCategory` takes one digit (DEC-120).
4. **Licence.** The archived copy states none (DEC-133).
