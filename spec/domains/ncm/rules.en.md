# NCM items (`ncm`)

> Catalog (generated, do not edit): family `tax-and-classification-tables` · `ncm.format` (official, read), `ncm.isValid` (official, read), `ncm.parse` (official, read)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

The NCM (Nomenclatura Comum do Mercosul) classifies goods for trade. Its eight-digit item is printed `NNNN.NN.NN`, for example `0101.21.00`. The Siscomex file archived on 2026-12-20 has 10,516 items, all current on that date. The file also has chapter, heading and subheading rows, which are not items. For `0101.21` the file has no row: its heading is `0101.2` (`- Cavalos:`).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `siscomex-ncm` | Siscomex, NCM file (JSON download), Resolução Gecex 948/2026 | 1 | `Nomenclaturas[].Codigo`, ten characters (NNNN.NN.NN) | read | Read 2026-12-20. Header "Vigente em 20/12/2026". Every record has Data_Fim 31/12/9999 |

Data: licence not stated in the file (DEC-133). Version: Resolução Gecex 948/2026, as the file names it. dataVersion: 2026-12-20, the date the file says it is current (DEC-132).

What the sources do not settle: the `Ex` tariff extensions, which the file does not carry (DEC-125); the text of Resolução Gecex 948/2026 itself, which is not read here.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `ncm.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `ncm.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `ncm.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-3, C-NORM-4, C-NORM-7 and C-NORM-8 apply.
- Separators (C-NORM-3): the ASCII space at any position (DEC-11). A dot counts only in the printed place, `NNNN.NN.NN`, and only when the code is complete; a dot anywhere else is invalid as `ncm.R3` (DEC-244, which replaces the dot rule of DEC-125).
- Canonical form (C-NORM-6): eight ASCII digits, for example `01012100`.
- Display mask (`format`): `NNNN.NN.NN`, as the Siscomex file prints it.
- When a value fails both the shape rule (R1) and the membership rule (R2), the rule reported is R1 (DEC-242).
- The table keeps only the item codes, with no descriptions. The file's other rows are out (DEC-240).

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `ncm.R1` | An NCM item has eight digits. The Siscomex file prints it as NNNN.NN.NN, ten characters with two dots | format, parse, isValid | `siscomex-ncm`, `Codigo` | official | read |
| `ncm.R2` | A code is valid when it is one of the 10,516 items of the file. Chapters, headings and subheadings are not items. The file has the heading `0101.2`, and has no row `0101.21` (DEC-240) | isValid | `siscomex-ncm`, `Codigo` | official | read |
| `ncm.R3` | A dot counts only in the printed place, NNNN.NN.NN, and only when the code is complete; a dot anywhere else makes the value invalid (`format` and `parse` raise `invalid_input`; `isValid` is `false`). Spaces are separators at any position. `format` returns the mask of R1; `parse` returns the eight digits (DEC-244, DEC-125) | format, parse, isValid | DEC-244, C-NORM-3 | convention | n/a |

## Edge cases

- `"0101.21.00"`: valid. `format` and `parse` give `0101.21.00` and `01012100`.
- `"01012100"`: valid. No dot is needed.
- `"0101 21 00"`: valid. The space is a separator (C-NORM-3).
- `"0101.21"` (six digits; the file has no such row, only `0101.2`): `isValid` is `false`. `parse` raises `invalid_input` (R1).
- `"0101.21.001"` and `"0101.21.0"`: `isValid` is `false`. Not items.
- `"0101.21.00 Ex 01"`: `isValid` is `false`. The `Ex` extensions are not in the file (DEC-125).
- `""`: `format` and `parse` raise `invalid_input`.
- Letters or full-width digits: invalid.

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `0101.21.00` | isValid | true | R1, R2 | official | `siscomex-ncm`, record `0101.21.00` (its description: "-- Reprodutores de raça pura") |
| `0101.2` | isValid | false | R2 | derived | heading row of the file (`- Cavalos:`), not an item |
| `0101.21` | isValid | false | R2 | derived | not a row of the file, nor an item |
| `01012100` | format | `0101.21.00` | R1, R3 | derived | canonical form to mask |
| `0101 21 00` | parse |
| `01.01.21.00` | parse | `invalid_input` | R3 | derived | a dot outside the printed place (DEC-244) |

## Open points

1. **Ex extensions.** The file has none. Out of scope until the Nomenclatura's Ex list is read (DEC-125).
2. **Act.** Resolução Gecex 948/2026 is named by the file but not read.
3. **Snapshot.** The rules describe the file as it was on 2026-12-20. Later changes are not checked.
4. **Licence.** The file states none (DEC-133).
