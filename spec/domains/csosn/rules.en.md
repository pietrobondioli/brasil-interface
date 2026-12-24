# Simples Nacional CSOSN (`csosn`)

> Catalog (generated, do not edit): family `tax-and-classification-tables` · `csosn.isValid` (official, read)

> The PT-BR text is normative (C-DOC-1). This text must carry the same rule ids as `rules.pt-br.md`.

## What it is

The CSOSN (Código de Situação da Operação no Simples Nacional, the operation code for Simples Nacional) has 3 digits. For a Simples Nacional taxpayer it replaces the CST Table B, and it is only used when the CRT (Código de Regime Tributário, the tax regime code) is 1 or 4. The set has 10 codes. The CRT and the CSOSN are in the Convênio s/nº of 15/12/1970, Annex III and Annex III-A.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `confaz-cvsn-1970` | Convênio s/nº of 15/12/1970 (consolidated), Annex III (CRT) and Annex III-A (CSOSN), with explanatory notes | 1 | Art. 5º-B (CSOSN); Annex III-A (table of 10 codes, Ajuste SINIEF 39/23, effective 01.10.24); explanatory note of Annex III-A (use only with CRT 1 or 4) | read | Read from the archived text. Annex III-A has no earlier version in the archive, so there is no code history to check |

Gap to record: art. 5º-B takes effect on 01.12.23, but Annex III-A takes effect on 01.10.24. This document uses the set of 10 codes in force from 01.10.24. What applied between 01.12.23 and 30.09.24 has not been checked.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `csosn.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4 and C-NORM-7 apply.
- Separators (C-NORM-3): the ASCII space, at any position: the ends by C-NORM-2, the inside by C-NORM-3 (DEC-155). No other separator.
- Alphabet: 3 ASCII digits.
- Canonical form: `ABC`, for example `101`.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `csosn.R1` | After normalisation, the value has 3 ASCII digits | isValid | `confaz-cvsn-1970` (Annex III-A, 3-digit code); C-NORM-7 | official | read |
| `csosn.R2` | Spaces are removed at any position: those at the ends by C-NORM-2, those inside the value by C-NORM-3 (DEC-155). Any other character makes the value invalid | isValid | C-NORM-3, C-NORM-4 | convention | n/a |
| `csosn.R3` | The value is one of the 10 codes of Annex III-A: 101, 102, 103, 201, 202, 203, 300, 400, 500, 900 | isValid | `confaz-cvsn-1970` (Annex III-A, table of codes) | official | read |
| `csosn.R4` | The CSOSN is only used on the document when the CRT is 1 or 4. `isValid` does not take the CRT and does not check this | none (use rule) | `confaz-cvsn-1970` (Annex III-A, explanatory note: "exclusivamente quando o CRT for igual a '1' ou '4'") | official | read |
| `csosn.R5` | `isValid` is true when R1 to R3 hold. R4 is a use rule, outside `isValid` | isValid | conjunction of R1 to R3 | convention | n/a |

Table of codes in force (short descriptions; the full text is in Annex III-A):

| Code | Short description |
|---|---|
| 101 | Taxed under Simples Nacional, with credit allowed |
| 102 | Taxed under Simples Nacional, without credit allowed |
| 103 | ICMS exemption under Simples Nacional for a gross revenue band |
| 201 | Taxed, with credit allowed and ICMS charged by tax substitution |
| 202 | Taxed, without credit allowed and ICMS charged by tax substitution |
| 203 | Exemption for a gross revenue band and ICMS charged by tax substitution |
| 300 | Immune |
| 400 | Not taxed under Simples Nacional |
| 500 | ICMS previously charged by tax substitution (substituted) or by advance payment |
| 900 | Others |

## Edge cases

- `""` and `"   "`: `isValid` false (R1). Convention.
- `"101"`: valid. Code with credit allowed.
- `"900"`: valid. Code "Others".
- `"500"`: valid as a CSOSN. The same value is a valid CST (A = 5, BB = 00, `cst`), with another meaning. The two sets do not mix: the use depends on the CRT.
- `"102"`: valid as a CSOSN. It is also a valid CST (A = 1, BB = 02). Same text, two different codes, depending on the CRT.
- `"104"`: invalid (R3). Not in the table.
- `"000"`: invalid (R3).
- `"012"`: invalid (R3). It is a revoked CST value, not a CSOSN.
- `"1001"` (4 digits): invalid (R1).
- `"10"` (2 digits): invalid (R1).
- `"A01"` (a letter) and `"1.01"` (another separator): invalid (R2). `"1 01"` (space inside): valid, as `101` (R2, C-NORM-3).
- A value of more than 256 characters: `isValid` false without further work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `101` | isValid | true | R1, R3 | derived | Annex III-A, code 101 |
| `900` | isValid | true | R1, R3 | derived | Annex III-A, code 900 |
| `500` | isValid | true | R1, R3 | derived | Annex III-A, code 500 |
| `104` | isValid | false | R3 | derived | 104 is not in Annex III-A |
| `000` | isValid | false | R3 | derived | 000 is not in Annex III-A |
| `1001` | isValid | false | R1 | derived | 4 digits |
| ` 101 ` | isValid | true | R1, R3 | derived | spaces at the ends (C-NORM-2) |

Properties (C-SIG-3): this version has no `format` or `parse` for the CSOSN, so there is no round-trip property to check.

## Open points

1. **Effect between 01.12.23 and 30.09.24.** Art. 5º-B cites the CSOSN from 01.12.23, but Annex III-A only takes effect on 01.10.24. We do not know which table applied in that gap. Next step: read the earlier wording of art. 5º-B and Annex III-A in the archived text, if there is one, or in Ajuste SINIEF 39/23.
2. **Use with CRT** (R4). `isValid` accepts 101 even with CRT 3. If the product must block this combination, the function has to take the CRT as an input. That is a product decision (DEC-113).
