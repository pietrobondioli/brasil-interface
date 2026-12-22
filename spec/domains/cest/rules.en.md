# CEST (`cest`)

> Catalog (generated, do not edit): family `tax-and-classification-tables` · `cest.format` (official, read), `cest.get` (official, read, no contract yet), `cest.isValid` (official, read, no contract yet), `cest.parse` (official, read)

> The PT-BR text is normative (C-DOC-1). This text must carry the same rule ids as `rules.pt-br.md`.

## What it is

The CEST (Código Especificador da Substituição Tributária, the code that specifies goods under ICMS tax substitution) has 7 digits, written as `SS.III.SS`. It identifies a good under the ICMS tax substitution regime, by Convênio ICMS 142/2018. The first two digits are the segment (Annex I), the next three are the item within the segment and the last two are the item's specification. Each item links to one or more NCM/SH positions.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `conv-icms-142-2018` | Convênio ICMS 142/2018 (CEST), consolidated text from the CONFAZ, read on 22/12/2026 (`spec/evidence/conv-icms-142-2018.html`, sha256 `ae6540b1…`): clause sixth, item IV, and Annexes I to XXIX | 1 | Clause sixth, IV, paragraphs a to c; Annex I (segments, column CÓDIGO DO SEGMENTO); Annexes II to XXVII (items with CEST, NCM and description); the correction of Annex XXVII in Annex XXIX | read | Keeps the history of amendments in notes. Last amendment included: Convênio ICMS 107/26, effective 01.11.26 (Annex XX). |

Annex I lists 25 segment codes: 01 to 14, 16, 17, 19 to 26 and 28. The ITEM column of Annex I is only a row counter. The code is in the CÓDIGO DO SEGMENTO column. Annex I has no segments 15, 18 or 27.

Which items are in force after the amendment notes is settled by the table `spec/data/cest.json`, built by `spec/tools/cest_data.py` (rule R5). Superseded, revoked and amended rows are listed in `spec/data/cest.changes.md`.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cest.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `cest.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `cest.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `cest.get` | lookup | `(value: string) -> Cest \| none` | none | none (returns `none`) |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4 and C-NORM-7 apply. C-NORM-5 does not (digits only).
- Separators (C-NORM-3): the dot `.` and the ASCII space, at any position.
- Alphabet: 7 ASCII digits. Positions 1 and 2, segment; positions 3 to 5, item; positions 6 and 7, specification.
- Canonical form: `0100100`. Display mask: `01.001.00` (`SS.III.SS`).

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `cest.R1` | After normalisation, the value has 7 ASCII digits | all | `conv-icms-142-2018` (clause sixth, IV: "composto por 7 (sete) dígitos"); C-NORM-7 | official | read |
| `cest.R2` | Positions 1 and 2: segment of the good. Positions 3 to 5: item within the segment. Positions 6 and 7: specification of the item | all | `conv-icms-142-2018` (clause sixth, IV, paragraphs a to c) | official | read |
| `cest.R3` | The separators are the dot and the ASCII space, at any position. Any other character makes the value invalid | all | C-NORM-3 | convention | n/a |
| `cest.R4` | The segment (positions 1 and 2) must be one of the 25 codes in the CÓDIGO DO SEGMENTO column of Annex I (`spec/data/cest-segments.json`): 01 to 14, 16, 17, 19 to 26 and 28 | isValid, get | `conv-icms-142-2018` (Annex I, column CÓDIGO DO SEGMENTO) | official | read |
| `cest.R5` | `isValid` is true when the code passes R1, R2 and R4 and is an item in force in `spec/data/cest.json` (CEST, ANEXO, ITEM, NCM, DESCRICAO), on 22/12/2026. A row is in force when it is not prior text (a note "Redação original" or "Redação anterior", with an end date or "sem efeitos", or a row in the superseded colour) and is not REVOGADO. "Nova redação" and "Acrescido" count | isValid | `conv-icms-142-2018` (Annexes II to XXVII and their amendment notes; the correction in Annex XXIX) | official | read |
| `cest.R6` | `get` returns the data of the item in force for the code: the canonical code, the segment (name from Annex I, `spec/data/cest-segments.json`), the description, the item number (ITEM), the annex and the NCM list as printed in the source. It returns `none` when R5 does not hold (C-NULL-1). The output shape for a code in more than one annex is open (point 4) | get | `conv-icms-142-2018` (columns of each annex: ITEM, CEST, NCM/SH, DESCRIÇÃO; Annex I) | official | read |
| `cest.R7` | `format` returns `SS.III.SS` from a value that satisfies R1 and R3. It does not check R4 and R5 (C-SIG-2) | format | `conv-icms-142-2018` (form `01.001.00` in the annexes); C-SIG-2 | official | read |
| `cest.R8` | `parse` returns the canonical form (7 digits) of a value that satisfies R1 and R3. It does not check R4 and R5 (C-SIG-2) | parse | C-NORM-6, C-SIG-2 | convention | n/a |

## Edge cases

- `""` and `"   "`: `isValid` false; `format` and `parse` give `invalid_input` (R1); `get` gives `none`. Convention.
- `"01.001.00"`, `"0100100"` and `" 01 001 00 "`: valid (R3). All three give the canonical form `0100100`.
- `"01.001.0"` (6 digits): invalid (R1). No padding.
- `"99.999.99"`: invalid (R4). Segment 99 is not in Annex I.
- `"27.000.00"`: invalid (R4). Segment 27 is not in Annex I.
- `"15.001.00"` and `"18.001.00"`: invalid (R4). Segments 15 and 18 are not codes in Annex I (see the sources above).
- `"01.110.00"`: invalid (R5). Item 110.0 of Annex II was revoked by Convênio ICMS 165/19.
- `"01.001.0A"`: invalid (R1). A letter in place of a digit.
- `"０１.００１.００"` (full-width digits): invalid (C-NORM-4).
- A value of more than 256 characters: `isValid` false without further work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `01.001.00` | isValid | true | R1, R2, R4, R5 | official | `conv-icms-142-2018` (Annex II, item 1.0, segment 01 Autopeças) |
| `01.001.00` | get | segment `Autopeças`; description "Catalisadores em colmeia cerâmica ou metálica para conversão catalítica de gases de escape de veículos e outros catalisadores"; NCM `3815.12.10 3815.12.90` | R6 | official | `conv-icms-142-2018` (Annex II, item 1.0) |
| `01.110.00` | isValid | false | R5 | official | `conv-icms-142-2018` (Annex II, item 110.0, revoked by Convênio ICMS 165/19) |
| `15.001.00` | isValid | false | R4 | official | `conv-icms-142-2018` (Annex I: there is no code 15) |
| `0100100` | format | `01.001.00` | R7 | derived | canonical form of `01.001.00` |
| `0100100` | isValid | true | R3, R5 | derived | canonical form of `01.001.00` |
| `99.999.99` | isValid | false | R4 | derived | segment 99 not in Annex I |
| `01.001.0` | parse | `invalid_input` | R1 | derived | 6 digits |
| `01.001.0A` | isValid | false | R1 | derived | letter |

Round-trip properties (C-SIG-3): for every `x` where `parse(x)` succeeds, `parse(format(x)) == parse(x)` and `isValid(format(x)) == isValid(x)`.

## Open points

1. **Item data table (R5 and R6): built in this step.** `spec/data/cest.json` has 1,218 rows in force on 22/12/2026, for 1,012 codes. The rows in force were checked one by one against the archived HTML, and the total of 1,598 rows with a CEST matches the count in the HTML. The packages do not use the table yet; that is for the contract step.
2. **Segments 15 and 18.** They are not codes in Annex I: the ITEM column runs from 1 to 25, but the CÓDIGO column skips 15 and 18. R4 and the examples use the CÓDIGO column. (This corrects the list "01 to 26 and 28" in earlier text.)
3. **NCM as printed in the source.** 122 rows in force have an NCM that is not a code: truncated (`4010.3`, `8421.9`), a chapter (`Capítulo 33`, 10 rows) or empty (2 rows, item `999.0` in Annexes II and XXVI). The table keeps the text as printed, and the list is in `spec/data/cest.changes.md`. Decide whether the NCM is corrected from another source (`siscomex-ncm`, which has no document yet) or stays as it is.
4. **A code in more than one annex.** 206 codes in force appear in two annexes; in 195 of them the NCM and description are the same (for example `03.003.00` in Annex IV, item 3.0, and in Annex XXVII, item 3.0). Does `get` return one record per code or one per row? The signature `Cest | none` assumes one record. Decision for the owner.
5. **Licence of the text.** The CONFAZ site states no licence. The table is derived from the official text of the Convênio. Decision for the owner, as DEC-121 is for CBO.
6. **Correction of Annex XXIX (DOU of 31.12.18).** Items 6 and 7 repeat the 2018 original text, which the notes of Annex XXVII replaced. They are not in force. No action pending; it is the only part of the source with this case.
7. **A note that names another item.** A note (`Redação anterior ... item 2.3`) sits between two rows of item 3.1 in Annex XXVII. It was applied to the item 3.1 row, and the case is listed in `spec/data/cest.changes.md`. Check the official source to see whether the number is right.
