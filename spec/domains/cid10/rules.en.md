# ICD-10 (`cid10`)

> Catalog (generated, do not edit): family `tax-and-classification-tables` · `cid10.format` (official, read, no contract yet), `cid10.get` (official, read, no contract yet), `cid10.isValid` (official, read, no contract yet), `cid10.parse` (official, read, no contract yet)

> The PT-BR text is normative (C-DOC-1). This text must carry the same rule ids as `rules.pt-br.md`.

## What it is

The CID-10 (Classificação Estatística Internacional de Doenças e Problemas Relacionados à Saúde, 10th revision, known in English as ICD-10) is the disease code list used by SUS, published by DATASUS. Each code has 3 characters (one letter and two digits, for a category) or 4 characters (the category, a dot and one digit, for a subcategory). This document follows the DATASUS edition V2008. CID-11 is not in the package (DEC-66).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `datasus-cid10` | DATASUS, CID-10, edition V2008: file `CID10CSV.zip`, with `CID-10-SUBCATEGORIAS.CSV` and `CID-10-CATEGORIAS.CSV` | 1 | `CID-10-SUBCATEGORIAS.CSV`, columns SUBCAT, CLASSIF, RESTRSEXO, CAUSAOBITO, DESCRICAO | read | Both archived CSV files read. 12,451 code rows and 2,045 categories. The file carries no edition date. The archived index page is only a site map |

What the source **does not** settle: the edition date and how it relates to later WHO revisions. It also does not say whether CLASSIF, RESTRSEXO and CAUSAOBITO count toward validity. This version treats the three only as record data (R7 and DEC-106).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cid10.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `cid10.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `cid10.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `cid10.get` | lookup | `(value: string) -> Cid10 \| none` | none | none (returns `none`) |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-5 and C-NORM-7 apply.
- Separators (C-NORM-3): the dot `.` and the ASCII space, at any position.
- Alphabet: position 1, one ASCII letter `A`-`Z` (the letter `U` is included: codes `U04` and `U80` to `U99` are in the list); positions 2 and 3, ASCII digits; position 4, one ASCII digit when present.
- Canonical length: 3 or 4 characters after normalisation.
- Canonical form: `A000` (4 characters, no dot) or `A09` (3 characters).
- Display mask: `A00.0` for 4 characters, as in the `DESCRABREV` column of the CSV. For 3 characters, no dot.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `cid10.R1` | After normalisation, the value has 3 or 4 characters: one ASCII letter `A`-`Z`, two ASCII digits and, if there are four characters, one ASCII digit. All 12,451 codes in the CSV have this form | all | `datasus-cid10` (SUBCAT); C-NORM-4, C-NORM-7 | official | read |
| `cid10.R2` | The separators are the dot and the ASCII space, at any position. Any other character makes the value invalid | all | C-NORM-3 | convention | n/a |
| `cid10.R3` | A code is valid when, after R1 and R2, it appears in the SUBCAT column of `CID-10-SUBCATEGORIAS.CSV`. The list has 263 codes of 3 characters (categories with no subdivision) and 12,188 of 4 characters. A category with subdivisions is not valid by itself: `A00` has `A000`, `A001` and `A009` | isValid | `datasus-cid10` (SUBCAT) | official | read |
| `cid10.R4` | `format` returns `AAA.D` for 4 characters and `AAA` for 3, from the canonical form. It does not check R3 (C-SIG-2) | format | `datasus-cid10` (DESCRABREV starts with the dotted form); C-SIG-2 | official | read |
| `cid10.R5` | `parse` returns the canonical form of a value that satisfies R1 and R2. It does not check R3 (C-SIG-2) | parse | C-NORM-6, C-SIG-2 | convention | n/a |
| `cid10.R6` | `get` returns the record of the code's row (R3): the canonical form, the description (DESCRICAO) and the columns CLASSIF, RESTRSEXO and CAUSAOBITO. It returns `none` when R3 does not hold (C-NULL-1) | get | `datasus-cid10` (SUBCAT, DESCRICAO and flag columns) | official | read |
| `cid10.R7` | CLASSIF, RESTRSEXO and CAUSAOBITO are record data. `isValid` does not use them: the function takes no sex (DEC-106) | isValid | `datasus-cid10` (columns); DEC-106 | convention | n/a |

Worked example of R3 (from the CSV, rechecked here):

- `A00.0` becomes `A000` (R2). It is in the SUBCAT column with the description "Cólera devida a Vibrio cholerae 01, biótipo cholerae". Valid.
- `A00` stays `A00`. It is not in the SUBCAT column: the category has `A000`, `A001` and `A009`. Invalid.
- `A09` stays `A09`. It is in the SUBCAT column with 3 characters: a category with no subdivision. Valid.

## Edge cases

- `""` and `"   "`: `isValid` false; `format` and `parse` give `invalid_input` (R1); `get` gives `none` (C-NULL-1). Convention.
- `"A00.0"`, `"A000"` and `" a00.0 "`: valid. All three give the canonical form `A000` (R2, C-NORM-5).
- `"A09"`: valid. A category with no subdivision (R3).
- `"A00"`: invalid (R3). A category with subdivisions.
- `"A.00"`: the dot goes in step R2 and the value becomes `A00`. Invalid for the same reason.
- `"A0000"` (5 characters): invalid (R1).
- `"U80"`: invalid (R3), because it has `U800`, `U801` and `U808`. `"U80.1"` is valid (`U801`).
- `"Z99.9"`: valid. It is `Z999` in the CSV.
- `"C50.0"`: valid (`C500`, malignant neoplasm of nipple and areola).
- `"A0O.0"` (letter `O` in place of zero): invalid (C-NORM-4).
- `"1A00"` (digit in place of the letter): invalid (R1).
- `"Ａ00.0"` (full-width letter): invalid (C-NORM-4).
- `"B99"`: valid. A category with no subdivision.

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `A00.0` | isValid | true | R1 to R3 | official | `datasus-cid10` (SUBCAT, `A000`) |
| `A09` | isValid | true | R3 | official | `datasus-cid10` (SUBCAT, 3 characters) |
| `C50.0` | isValid | true | R3 | official | `datasus-cid10` (SUBCAT, `C500`) |
| `U80.1` | isValid | true | R3 | official | `datasus-cid10` (SUBCAT, `U801`) |
| `Z99.9` | isValid | true | R3 | official | `datasus-cid10` (SUBCAT, `Z999`) |
| `A00` | isValid | false | R3 | derived | category with subdivisions |
| `U80` | isValid | false | R3 | derived | category with subdivisions |
| `a00.0` | parse | `A000` | R2, R5 | convention | C-NORM-5 |
| `A0000` | isValid | false | R1 | derived | 5 characters |
| `A0O.0` | isValid | false | R1 | derived | letter `O` in place of zero |
| `A00.0` | get | record with `A000` and the CSV description | R6 | official | `datasus-cid10` (SUBCAT) |
| `A00` | get | `none` | R6 | derived | no row |

Round-trip properties (C-SIG-3): for every `x` where `parse(x)` succeeds, `parse(format(x)) == parse(x)` and `isValid(format(x)) == isValid(x)`.

## Open points

1. **Edition.** The CSV is the DATASUS edition V2008 and carries no date. The WHO publishes revisions. Until a source says which edition the SUS uses today, the codes are those of this edition. Next step: find the edition date or note on the DATASUS site itself.
2. **Sex and cause-of-death restrictions** (DEC-106). `RESTRSEXO` (F or M) and `CAUSAOBITO` (N) are record data. `isValid` does not check them. The recommendation is not to check them.
3. **Meaning of CLASSIF** (`*` and `+`). The CSV marks 378 subcategories with `*` or `+`, but does not say what each mark means. The DATASUS usage page (`descrcsv.htm`) may say. It has not been read for this point.
4. **CID-11 is outside the package** (DEC-66). CID-11 has the CC BY-ND licence. It is not archived or used here.
