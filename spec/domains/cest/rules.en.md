# CEST (`cest`)

> Catalog (generated, do not edit): family `tax-and-classification-tables` · `cest.format` (official, read), `cest.get` (official, read, no contract yet), `cest.isValid` (official, read, no contract yet), `cest.parse` (official, read)

> The PT-BR text is normative (C-DOC-1). This text must carry the same rule ids as `rules.pt-br.md`.

## What it is

The CEST (Código Especificador da Substituição Tributária, the code that specifies goods under ICMS tax substitution) has 7 digits, written as `SS.III.SS`. It identifies a good under the ICMS tax substitution regime, by Convênio ICMS 142/2018. The first two digits are the segment (Annex I), the next three are the item within the segment and the last two are the item's specification. Each item links to one or more NCM/SH positions.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `conv-icms-142-2018` | Convênio ICMS 142/2018 (CEST), consolidated text from the CONFAZ, read on 22/12/2026 (`spec/evidence/conv-icms-142-2018.html`, sha256 `ae6540b1…`): clause sixth, item IV, and Annexes I to XXIX | 1 | Clause sixth, IV, paragraphs a to c; Annex I (segments, column CÓDIGO DO SEGMENTO); Annexes II to XXVII (items with CEST, NCM and description); the correction of Annex XXVII in Annex XXIX | read | Keeps the history of amendments in notes. Last amendment included: Convênio ICMS 107/26, effective 01.11.26 (Annex XX). Licence: official act, not protected by copyright (Lei 9.610/1998, art. 8, IV; `lei-9610-1998`). Credit: CONFAZ and Convênio ICMS 142/2018 (DEC-156). |

Annex I lists 25 segment codes: 01 to 14, 16, 17, 19 to 26 and 28. The ITEM column of Annex I is only a row counter. The code is in the CÓDIGO DO SEGMENTO column. Annex I has no segments 15, 18 or 27.

Which items are in force after the amendment notes is settled by the table `spec/data/cest.json`, built by `spec/tools/cest_data.py` (rule R5). Superseded, revoked and amended rows are listed in `spec/data/cest.changes.md`.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cest.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `cest.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `cest.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `cest.get` | lookup | `(value: string) -> Cest \| none` | none | none (returns `none`) |

## Return of `get`

`cest.get` returns `Cest` or `none` (DEC-156). `Cest` is a record for one code:

- `cest`: the canonical code (`0100100`).
- `segment`: the segment name in Annex I (`spec/data/cest-segments.json`).
- `items`: the items in force for the code, in annex order (II before XXIX, by the Roman numerals) and, within an annex, in the order they appear. Each item has `annex` (Roman numerals, `II`), `item` (as printed in the annex, `1.0`), `ncm` (list of texts, rule R9) and `description`.

A code in two annexes returns both items, even when they are the same. A code with no row in force returns `none`.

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
| `cest.R6` | `get` returns the record of the code (section Return of `get`): the canonical code, the segment name and the items in force for the code, each with annex, item, NCM and description. It returns `none` when the code has no row in force (C-NULL-1) | get | `conv-icms-142-2018` (columns of each annex: ITEM, CEST, NCM/SH, DESCRIÇÃO; Annex I) | official | read |
| `cest.R7` | `format` returns `SS.III.SS` from a value that satisfies R1 and R3. It does not check R4 and R5 (C-SIG-2) | format | `conv-icms-142-2018` (form `01.001.00` in the annexes); C-SIG-2 | official | read |
| `cest.R8` | `parse` returns the canonical form (7 digits) of a value that satisfies R1 and R3. It does not check R4 and R5 (C-SIG-2) | parse | C-NORM-6, C-SIG-2 | convention | n/a |
| `cest.R9` | Each NCM is a list of texts exactly as printed in the source. An entry starts at a text of three or more digits, or at "Capítulo" or "Capítulos"; the other texts stay in the entry before them. Joining the list with spaces gives the printed cell. An entry can be a full code, a prefix (`4010.3`) or a chapter (`Capítulo 33`), and is not always a valid NCM. An empty cell gives an empty list. Nothing is completed, dropped or fixed | get | `conv-icms-142-2018` (NCM/SH columns of each annex); `spec/tools/cest_data.py` | convention | n/a |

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
- `get` of a code with rows in two annexes returns both items, in annex order, even when they are the same (`03.003.00`, Annexes IV and XXVII).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `01.001.00` | isValid | true | R1, R2, R4, R5 | official | `conv-icms-142-2018` (Annex II, item 1.0, segment 01 Autopeças) |
| `01.001.00` | get | `cest` `0100100`; `segment` `Autopeças`; one item: annex `II`, item `1.0`, `ncm` `["3815.12.10", "3815.12.90"]`, description "Catalisadores em colmeia cerâmica ou metálica para conversão catalítica de gases de escape de veículos e outros catalisadores" | R6, R9 | official | `conv-icms-142-2018` (Annex II, item 1.0) |
| `03.003.00` | get | `cest` `0300300`; two items, annex `IV` and annex `XXVII`, both item `3.0`, same `ncm` `["2201.10.00", "2201.90.00"]` and same description | R6, R9 | official | `conv-icms-142-2018` (Annexes IV and XXVII, item 3.0) |
| `01.110.00` | isValid | false | R5 | official | `conv-icms-142-2018` (Annex II, item 110.0, revoked by Convênio ICMS 165/19) |
| `15.001.00` | isValid | false | R4 | official | `conv-icms-142-2018` (Annex I: there is no code 15) |
| `0100100` | format | `01.001.00` | R7 | derived | canonical form of `01.001.00` |
| `0100100` | isValid | true | R3, R5 | derived | canonical form of `01.001.00` |
| `99.999.99` | isValid | false | R4 | derived | segment 99 not in Annex I |
| `01.001.0` | parse | `invalid_input` | R1 | derived | 6 digits |
| `01.001.0A` | isValid | false | R1 | derived | letter |

Round-trip properties (C-SIG-3): for every `x` where `parse(x)` succeeds, `parse(format(x)) == parse(x)` and `isValid(format(x)) == isValid(x)`.
