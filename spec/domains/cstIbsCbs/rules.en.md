# CST IBS/CBS codes (`cstIbsCbs`)

> Catalog (generated, do not edit): family `tax-and-classification-tables` · `cstIbsCbs.get` (consensus, read), `cstIbsCbs.isValid` (consensus, read)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

The CST IBS/CBS (Código de Situação Tributária) is a three-digit code for the tax situation of an operation under IBS and CBS. The SVRS portal lists 18 codes. Every cClassTrib code (see `classTrib`) begins with one of them.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `svrs-cclasstrib` | SVRS portal, Classificação Tributária (CST list) | 2 | the CST list (18 codes) | read | Portal page snapshot, 2026-12-20. The page gives no version and no licence |
| `svrs-informe-tecnico` | Informe Técnico 2025.002 v1.71 (October 2026), third-party copy | 1 | the text, sections 02 and 03 | read | Read 2026-12-22 (see `classTrib`). The text has no CST code list |
| `lc-214-2025` | LC 214/2025 | 1 | the text on the IBS and CBS regime | read | Names the regime, not the codes |

Data: licence not stated on the page (DEC-133). Version: not stated on the page (see `classTrib`). dataVersion: 2026-12-20, the snapshot date (DEC-132).

What the sources do not settle: the CST code list in the Informe's spreadsheet, which is not archived (see `classTrib`). Until it is read, the label is `consensus` (DEC-128).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cstIbsCbs.get` | lookup | `(value: string) -> record or none` | none | none (C-NULL-1) |
| `cstIbsCbs.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |

A record is `{code, description, validFrom, validUntil}`: the three-digit code, its description as printed, and its validity (`validFrom`, `validUntil`; `validUntil` is null while the row is in force).

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-3, C-NORM-4, C-NORM-7 and C-NORM-8 apply.
- Separators (C-NORM-3): the ASCII space at any position (DEC-11). The page prints no separator.
- Canonical form: three ASCII digits, for example `000`.
- Display mask: none. There is no `format`.
- When a value fails both the shape rule (R1) and the membership rule (R2), the rule reported is R1 (DEC-242). The table is built and checked by `spec/tools/classtrib_data.py` (DEC-241).
- Validity (DEC-245): the page gives each CST a start date (`validFrom`) and no end date, so `get` returns `validUntil` as null for all 18.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `cstIbsCbs.R1` | A CST IBS/CBS code has three digits | get, isValid | `svrs-cclasstrib`, CST list | consensus | read |
| `cstIbsCbs.R2` | A value is valid when, after R1, it is one of the 18 codes on the SVRS list: 000, 010, 011, 200, 220, 221, 222, 400, 410, 510, 515, 550, 620, 800, 810, 811, 820, 830 (DEC-128) | isValid | `svrs-cclasstrib`, CST list | consensus | read |
| `cstIbsCbs.R3` | `get` returns `code` and `description`, as printed on the portal: for example `410` with `Imunidade e não incidência`, and its validity: `validFrom` (the page's start date) and `validUntil` (the end date, null while in force; none of the 18 has one) (DEC-245). It returns `none` when R1 or R2 does not hold (C-NULL-1) | get | `svrs-cclasstrib`, CST list | convention | n/a |

## Edge cases

- `""`: `isValid` is `false`. `get` gives none (C-NULL-1).
- `"000"`: valid. Description `Tributação integral`.
- `"001"` and `"0000"`: `isValid` is `false`.
- `"00"`: `isValid` is `false`. `get` gives none.
- `" 410 "`: valid after trim.
- `"4 10"`: valid, as `"410"` (C-NORM-3).
- `"41O"` (letter O for zero): `isValid` is `false`.

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `830` | isValid | true | R1, R2 | consensus | `svrs-cclasstrib`, CST list |
| `550` | get | description `Suspensão` | R1, R3 | consensus | `svrs-cclasstrib`, CST list |
| `001` | isValid | false | R2 | derived | not on the page |

## Open points

1. **Spreadsheet.** The CST list is in the Informe's spreadsheet, which is not archived. Without it the label cannot be `official` (DEC-128).
2. **Snapshot.** The list is a snapshot of 2026-12-20. Later changes are not checked.
3. **Completeness.** The page's list may differ from the Informe. Only the Informe settles completeness.
4. **Regime.** LC 214/2025 names the regime, not the codes.
