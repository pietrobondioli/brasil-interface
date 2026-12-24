# cClassTrib codes (`classTrib`)

> Catalog (generated, do not edit): family `tax-and-classification-tables` · `classTrib.get` (consensus, read), `classTrib.isValid` (consensus, read)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

The cClassTrib (Código de Classificação Tributária) is a six-digit code that gives the IBS and CBS tax treatment of an item in the electronic tax document layout. The SVRS portal lists 173 codes. The first three digits of each code are a CST code (see `cstIbsCbs`). Every archived code keeps that structure.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `svrs-cclasstrib` | SVRS portal, Classificação Tributária (CST and cClassTrib lists) | 2 | the cClassTrib list (173 codes) and the CST list (18) | read | Portal page snapshot, 2026-12-20. The page gives no version and no licence |
| `svrs-informe-tecnico` | Informe Técnico 2025.002 v1.71 (October 2026), third-party copy | 1 | the version history (section 07) | read | Read 2026-12-22 from reformatributaria.com, not from SVRS. The text has no code list; the tables are in a spreadsheet and on the portal. It names the SVRS portal as the official location |
| `lc-214-2025` | LC 214/2025 | 1 | the text on the IBS and CBS regime | read | Names the regime, not the codes |

Data: licence not stated on the page (DEC-133). Version: the copy has every code that v1.70 created (000006, 200055, 200056, 400003, 400004, 550026 to 550029), so it is v1.70 or later. v1.71 changes indicators (indDIR for 410003 and 410999), which the copy does not have; so v1.70 and v1.71 are not told apart. dataVersion: 2026-12-20, the snapshot date (DEC-132).

What the sources do not settle: the exact version (v1.70 or v1.71), and the code list in the Informe's spreadsheet, which is not archived. Without the spreadsheet or an official copy, the label is `consensus`, not `official` (DEC-128).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `classTrib.get` | lookup | `(value: string) -> record or none` | none | none (C-NULL-1) |
| `classTrib.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |

A record is `{code, description, cst, validFrom, validUntil}`: the six-digit code, its description as printed, its CST code (the first three digits), and its validity (`validFrom`, `validUntil`; `validUntil` is null while the row is in force).

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-3, C-NORM-4, C-NORM-7 and C-NORM-8 apply.
- Separators (C-NORM-3): the ASCII space at any position (DEC-11). The page prints no separator. A hyphen or a dot is an invalid character.
- Canonical form: six ASCII digits, for example `000001`.
- Display mask: none. There is no `format`.
- When a value fails both the shape rule (R1) and the membership rule (R2), the rule reported is R1 (DEC-242). The table is built and checked by `spec/tools/classtrib_data.py` (DEC-241).
- Validity (DEC-245): 220001, 220002 and 220003 ended on 2026-01-01. They stay valid, because a row counts if it was ever in force (C-SIG-11), and `get` returns their `validUntil`. A date argument (`asOf`) can come later without breaking this.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `classTrib.R1` | A cClassTrib code has six digits. Its first three are a CST code of the `cstIbsCbs` table, so every code begins with one of the 18 CST codes (DEC-129) | get, isValid | `svrs-cclasstrib`, cClassTrib list and CST list | consensus | read |
| `classTrib.R2` | A value is valid when, after R1, it is one of the 173 codes on the SVRS list (DEC-128) | isValid | `svrs-cclasstrib`, cClassTrib list | consensus | read |
| `classTrib.R3` | `get` returns `code` (six digits), `description` (as printed on the portal), `cst` (the first three digits) and its validity: `validFrom` (the page's start date) and `validUntil` (the end date, null while the row is in force). A row that ended is still valid (C-SIG-11, DEC-245). It returns `none` when R1 or R2 does not hold (C-NULL-1) | get | `svrs-cclasstrib`, cClassTrib list | convention | n/a |

## Edge cases

- `""`: `isValid` is `false`. `get` gives none (C-NULL-1).
- `"000001"`: valid. Description `Situações tributadas integralmente pelo IBS e CBS.`. CST `000`.
- `"000007"`: not on the page. `isValid` is `false`.
- `"000-001"` and `"00001"`: invalid (R1).
- `" 410999 "`: valid after trim (C-NORM-3).
- `"41 0999"`: valid, as `"410999"` (C-NORM-3).
- `"550029"`: valid, description `Zona de Processamento de Exportação`. `550014` has the same description; equal descriptions do not make two codes one.
- `"000006"`: valid. The page prints its description as `Situações tributadas integralmente pelo IBS e CBS.realizadas por autônomo` (no space after the full stop). The text is kept as printed.

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `000001` | isValid | true | R1, R2 | consensus | `svrs-cclasstrib`, cClassTrib list |
| `550029` | get | description `Zona de Processamento de Exportação`, CST `550` | R1, R3 | consensus | `svrs-cclasstrib`, cClassTrib list |
| `000007` | isValid | false | R2 | derived | not on the page |
| `000-001` | isValid | false | R1 | derived | hyphen refused |

## Open points

1. **Spreadsheet and official copy.** The Informe read is v1.71, from a third party. Its spreadsheet of tables is not archived. To label the rules `official`, archive the spreadsheet or the portal copy and confirm the version (DEC-128).
2. **Snapshot.** The page is a snapshot of 2026-12-20. Changes after that date are not checked.
3. **Structure.** R1 uses the code prefix. It is not a separate lookup of the CST, which the page's grouping view would give (DEC-129).
4. **Licence.** The page states none (DEC-133).
