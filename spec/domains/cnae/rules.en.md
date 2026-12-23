# CNAE subclasses (`cnae`)

> Catalog (generated, do not edit): family `tax-and-classification-tables` · `cnae.format` (official, read), `cnae.get` (official, read), `cnae.isValid` (official, read), `cnae.parse` (official, read)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

CNAE (Classificação Nacional de Atividades Econômicas) classifies the economic activity of a company. Its finest level is the subclass, a seven-digit code such as `4929902`, printed `NNNN-N/NN` (`4929-9/02`) in the IBGE/CONCLA book for CNAE-Subclasses 2.3. The IBGE API gives 1,332 subclasses, and every id has seven digits.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `ibge-cnae-v23-livro` | IBGE/CONCLA, CNAE-Subclasses for Public Administration use, version 2.3 | 1 | section 1.6 (structure and codes); section 2.2 (codes and titles) | read | Read 2026-12-22 (608 pages). States that Resolução CONCLA 02/2018 was published in the DOU on 20/11/2018 and took effect on 01/01/2019. Prints the subclass as `0111-3/01` |
| `ibge-cnae-api` | IBGE, CNAE subclasses (API v2, `cnae/subclasses`) | 1 | fields `id` and `descricao` of each record | read | Read 2026-12-20. The response gives no version and no licence |

Data: neither the book nor the API states a licence (DEC-133); the book prints `© IBGE. 2020`. The table is treated as the municipality table is, with attribution to IBGE in the `NOTICE` file (DEC-214). Version: CNAE-Subclasses 2.3, with 21 sections, 87 divisions, 285 groups, 673 classes and 1,332 subclasses, as the book states them (the group and class totals do not match the codes; see Check). dataVersion: 2018-11-20, the publication date of Resolução CONCLA 02/2018 that approved the version (DEC-132).

Check (DEC-212): all 1,332 codes are printed in the book, and the book prints 8 more version 2.2 codes, outside the list (source-gaps/cnae.md). The book confirms 21 sections, 87 divisions and 1,332 subclasses. It states 285 groups and 673 classes, but the codes it prints give 283 and 671. The difference is exactly 2 groups and 2 classes with no subclass: groups 47.9 and 70.1, classes 47.90-3 and 70.10-7, printed in the book with no subclass under them. The book's totals may be carried over from CNAE 2.0 (not checked). The sources do not settle this (open point 3).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cnae.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `cnae.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `cnae.get` | lookup | `(value: string) -> record or none` | none | none (C-NULL-1) |
| `cnae.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |

A record is `{code, description}`: the seven-digit code and the `descricao` text as served.

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-3, C-NORM-4 and C-NORM-7 apply.
- Separators (C-NORM-3): the ASCII space at any position (DEC-11). The hyphen and the slash only in the printed form `NNNN-N/NN` (DEC-123).
- Canonical form: seven ASCII digits, for example `4929902`.
- Display mask (`format`): `NNNN-N/NN`, as the book prints it, for example `4929-9/02`.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `cnae.R1` | A subclass code has seven digits. All 1,332 records have a seven-digit id, and no id repeats | parse, get, isValid | `ibge-cnae-api`, field `id`; `ibge-cnae-v23-livro`, section 1.6 | official | read |
| `cnae.R2` | A code is valid when it is one of the 1,332 subclass ids the API served on 2026-12-20 (DEC-124) | get, isValid | `ibge-cnae-api`, field `id` | official | read |
| `cnae.R3` | `parse` returns the seven digits. It removes the spaces at any position (C-NORM-3), then accepts seven digits or the printed form `NNNN-N/NN`, returning its seven digits. Another mask, such as `NN.NN-N-NN`, is refused (DEC-123, DEC-155) | parse | `ibge-cnae-v23-livro`, section 2.2 (printed form) | official | read |
| `cnae.R4` | `get` returns the id and the `descricao` text as served, with case, accents and spaces unchanged | get | `ibge-cnae-api`, field `descricao` | convention | n/a |
| `cnae.R5` | `format` returns `NNNN-N/NN` for seven digits. It does not check the table (C-SIG-2) | format | `ibge-cnae-v23-livro`, sections 1.6 and 2.2 (example `0111-3/01`) | official | read |
| `cnae.R6` | A wrong value breaks the first rule of this order that fails. Over 256 characters (C-NORM-8), or a value that is not text: R1. Otherwise: (1) an ASCII symbol other than `-` and `/`: R3; (2) a letter, an accented letter, a non-ASCII digit or another character: R1; (3) a `-` or `/` outside the printed form `NNNN-N/NN`: R3; (4) another count of digits: R1 (DEC-211) | format, parse | DEC-211 | convention | n/a |

## Edge cases

- `""`: `parse` raises `invalid_input`. `isValid` is `false`.
- `"4929902"`: valid. `get` returns the record with its description (R2).
- `" 4929902 "`: valid once the spaces are removed.
- `"49 29902"`: valid, `parse` returns `4929902` (R3).
- `"4929-9/02"`: `parse` returns `4929902` (R3). `isValid` is `true`.
- `"49.29-9-02"`: `parse` raises `invalid_input` (R3). `isValid` is `false`. The book does not print this form.
- `"492990"` (six digits): `parse` raises `invalid_input`; so does `format` (R5).
- `"0000000"`: `isValid` is `false` and `get` returns nothing. Not a row.
- Full-width digits: invalid (C-NORM-4).

## Examples

| Input | Function | Result | Rules | Source type of the case | Source |
|---|---|---|---|---|---|
| `4929902` | get | record with `descricao` `TRANSPORTE RODOVIÁRIO COLETIVO DE PASSAGEIROS, SOB REGIME DE FRETAMENTO, INTERMUNICIPAL, INTERESTADUAL E INTERNACIONAL` | R2, R4 | official | `ibge-cnae-api`, id `4929902` |
| `1610204` | get | `descricao` `SERRARIAS SEM DESDOBRAMENTO DE MADEIRA EM BRUTO - RESSERRAGEM` | R2, R4 | official | `ibge-cnae-api`, id `1610204` |
| `4929903` | isValid | true | R2 | official | `ibge-cnae-api`, id `4929903` |
| `4929902` | format | `4929-9/02` | R5 | official | `ibge-cnae-v23-livro`, printed form |
| `4929-9/02` | parse | `4929902` | R3 | official | `ibge-cnae-v23-livro`, printed form |
| `49.29-9-02` | parse | `invalid_input` | R3 | derived | other mask, refused (DEC-123) |
| `0000000` | isValid | false | R2 | derived | not a row |

## Open points

1. **Label.** The rules are labelled `official` because the IBGE/CONCLA book and the IBGE API are publications of the responsible body. The API is the data; the book confirms the version and the mask (DEC-124). Pietro may prefer `consensus` for the list.
2. **Licence.** Neither the book nor the API states a licence (DEC-133). Decision of the coordinator (bob), DEC-214: the table is treated as the municipality table is, with attribution in `NOTICE`. This is not a licence IBGE publishes for the CNAE.
3. **Groups and classes.** The book states 285 groups and 673 classes; the 1,332 codes it prints (and the API's) give 283 and 671. The difference is exactly the groups 47.9 and 70.1 and the classes 47.90-3 and 70.10-7, which have no subclass. The book's totals may be carried over from CNAE 2.0 (not checked). No row of the table changes, because the table is at subclass level. See source-gaps/cnae.md.
