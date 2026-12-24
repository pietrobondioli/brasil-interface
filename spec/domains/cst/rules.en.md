# ICMS CST (`cst`)

> Catalog (generated, do not edit): family `tax-and-classification-tables` · `cst.isValid` (official, read)

> The PT-BR text is normative (C-DOC-1). This text must carry the same rule ids as `rules.pt-br.md`.

## What it is

The CST (Código de Situação Tributária, the tax situation code) for ICMS has 3 digits, in the form `ABB`. The first digit (A) is the origin of the good or service, from Table A. The next two (BB) are the ICMS taxation, from Table B. Both tables are in Annex I of the Convênio s/nº of 15/12/1970. For a Simples Nacional taxpayer with CRT 1 or 4, the document uses the CSOSN, not the CST (see `csosn`).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `confaz-cvsn-1970` | Convênio s/nº of 15/12/1970 (consolidated), Annex I (CST): Explanatory Note 1, Table A and Table B, with amendment notes | 1 | Annex I, Explanatory Note 1 ("três dígitos na forma ABB"); Table A; Table B; amendment notes of items 12, 13, 52, 72 and 74 | read | Read from the archived text, which keeps the history. The same text keeps old versions of Table B and the 2-digit CST. Those versions do not count. Amendments after the archived text have not been checked |

What the source **does not** settle: whether the Table B in the archived text is the latest. The amendment list of the archived text runs to Ajuste SINIEF 39/25. Later Ajustes are not in the archive.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cst.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4 and C-NORM-7 apply.
- Separators (C-NORM-3): the ASCII space, at any position: the ends by C-NORM-2, the inside by C-NORM-3 (DEC-155). No other separator.
- Alphabet: 3 ASCII digits. Position 1 (A), a digit from `0` to `8`. Positions 2 and 3 (BB), two Table B digits.
- Canonical form: `ABB`, for example `102`.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `cst.R1` | After normalisation, the value has 3 ASCII digits | isValid | `confaz-cvsn-1970` (Annex I, Explanatory Note 1: "três dígitos na forma ABB"); C-NORM-7 | official | read |
| `cst.R2` | Spaces are removed at any position: those at the ends by C-NORM-2, those inside the value by C-NORM-3 (DEC-155). Any other character makes the value invalid | isValid | C-NORM-3, C-NORM-4 | convention | n/a |
| `cst.R3` | The first digit (A) is from 0 to 8, by Table A in force: 0 national, except those in codes 3, 4, 5 and 8; 1 foreign, direct import, except the one in code 6; 2 foreign, bought in the domestic market, except the one in code 7; 3 national, import content above 40% and up to 70%; 4 national, made under the basic production processes; 5 national, import content up to 40%; 6 foreign, direct import, without domestic similar, on the CAMEX list; 7 foreign, bought in the domestic market, without domestic similar, on the CAMEX list; 8 national, import content above 70% | isValid | `confaz-cvsn-1970` (Annex I, Table A, wording given by Ajuste SINIEF 15/13 and later) | official | read |
| `cst.R4` | The last two digits (BB) are one of the 15 codes of Table B in force: 00, 02, 10, 15, 20, 30, 40, 41, 50, 51, 53, 60, 61, 70, 90. Codes 12, 13, 52, 72 and 74 were revoked by Ajuste SINIEF 20/24, from 09.07.24. The "sem efeitos" copies and the Ajuste SINIEF 11/19 block marked "sem efeitos" do not count | isValid | `confaz-cvsn-1970` (Annex I, Table B, wording given by Ajuste SINIEF 39/23, effective 01.12.23, and revocation notes) | official | read |
| `cst.R5` | `isValid` is true when R1 to R4 hold. There is no other validity rule for the CST | isValid | conjunction of R1 to R4 | convention | n/a |

Table A in force (origin; short descriptions, the full text is in Annex I):

| A | Short description |
|---|---|
| 0 | National, except those in codes 3, 4, 5 and 8 |
| 1 | Foreign, direct import, except the one in code 6 |
| 2 | Foreign, bought in the domestic market, except the one in code 7 |
| 3 | National, import content above 40% and up to 70% |
| 4 | National, made under the basic production processes |
| 5 | National, import content up to 40% |
| 6 | Foreign, direct import, without domestic similar, on the CAMEX list |
| 7 | Foreign, bought in the domestic market, without domestic similar, on the CAMEX list |
| 8 | National, import content above 70% |

Table B in force (ICMS taxation; short descriptions):

| BB | Short description |
|---|---|
| 00 | Fully taxed |
| 02 | Own single-stage taxation on fuels |
| 10 | Taxed, with ICMS due by tax substitution |
| 15 | Own single-stage taxation on fuels, with withholding liability |
| 20 | Taxed, with reduced tax base |
| 30 | Exempt or not taxed, with ICMS due by tax substitution |
| 40 | Exempt |
| 41 | Not taxed |
| 50 | Suspended |
| 51 | Deferred |
| 53 | Single-stage taxation on fuels, with deferred collection |
| 60 | ICMS previously charged by tax substitution or by advance payment |
| 61 | Single-stage taxation on fuels, previously charged |
| 70 | Taxed, with reduced tax base and ICMS due by tax substitution |
| 90 | Others |

## Edge cases

- `""` and `"   "`: `isValid` false (R1). Convention.
- `"000"`: valid. A = 0 and BB = 00 (R3, R4).
- `"102"`: valid. A = 1 and BB = 02.
- `"590"`: valid. A = 5 and BB = 90.
- `"500"`: valid as a CST (A = 5, BB = 00). The same value is another code in the CSOSN (`csosn`, 500 = ICMS previously charged). The two sets do not mix: the use depends on the document's CRT.
- `"012"`: invalid. BB = 12 was revoked (R4).
- `"052"`: invalid. BB = 52 was revoked (R4).
- `"072"` and `"074"`: invalid. BB = 72 and 74 were revoked (R4).
- `"900"`: invalid. A = 9 is not in Table A (R3).
- `"930"`: invalid (R3).
- `"090"`: valid (A = 0, BB = 90).
- `"00"` (2 digits): invalid (R1). The 2-digit form is no longer used.
- `"0000"` (4 digits): invalid (R1). No padding, no truncation.
- `"A00"` and `"0A0"`: invalid (R2).
- A value of more than 256 characters: `isValid` false without further work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `000` | isValid | true | R1, R3, R4 | derived | Table A `0` and Table B `00` |
| `102` | isValid | true | R1, R3, R4 | derived | Table A `1` and Table B `02` |
| `590` | isValid | true | R1, R3, R4 | derived | Table A `5` and Table B `90` |
| `012` | isValid | false | R4 | derived | BB `12` revoked by Ajuste SINIEF 20/24 |
| `052` | isValid | false | R4 | derived | BB `52` revoked by Ajuste SINIEF 20/24 |
| `900` | isValid | false | R3 | derived | A `9` outside Table A |
| `930` | isValid | false | R3 | derived | A `9` outside Table A |
| `00` | isValid | false | R1 | derived | 2 digits |

Properties (C-SIG-3): this version has no `format` or `parse` for the CST, so there is no round-trip property to check.

## Open points

1. **Version of Table B.** The archived text is consolidated and its amendment list runs to Ajuste SINIEF 39/25. Later amendments have not been checked. Next step: find the latest consolidation on the CONFAZ site and archive it.
2. **Explanatory Note 5** (codes 51 and 52 do not apply to operations from SP). It was revoked by Ajuste SINIEF 10/25. It does not affect `isValid`, because it is a use rule, not a validity rule.
3. **Use rules** (Explanatory Notes 4 and 6, and the CRT). They do not enter `isValid`. They belong to the fiscal document.
