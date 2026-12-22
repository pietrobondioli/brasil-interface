# CEST (`cest`)

> Catalog (generated, do not edit): family `tax-and-classification-tables` · `cest.format` (official, read, no contract yet), `cest.get` (official, read, no contract yet), `cest.isValid` (official, read, no contract yet), `cest.parse` (official, read, no contract yet)

> The PT-BR text is normative (C-DOC-1). This text must carry the same rule ids as `rules.pt-br.md`.

## What it is

The CEST (Código Especificador da Substituição Tributária, the code that specifies goods under ICMS tax substitution) has 7 digits, written as `SS.III.SS`. It identifies a good under the ICMS tax substitution regime, by Convênio ICMS 142/2018. The first two digits are the segment (Annex I), the next three are the item within the segment and the last two are the item's specification. Each item links to one or more NCM/SH positions.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `conv-icms-142-2018` | Convênio ICMS 142/2018 (CEST): clause sixth, item IV, and Annexes I to XXVI | 1 | Clause sixth, IV, paragraphs a to c; Annex I (segments); Annexes II to XXVI (items with CEST, NCM and description) | read | Read from the archived text, which keeps the history of amendments. Annex I lists segments 01 to 26 and 28. Segments 15 and 18 are in Annex I, but the archived text has no item with those segments. The text has about 1,054 distinct codes, with amendments |

What the source **does not** settle in final form: which items are in force after each amendment. That needs the notes of each item, and the data table for it is not built yet. So rule R5 cannot be implemented now.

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
| `cest.R4` | The segment (positions 1 and 2) must be in the Annex I list: 01 to 26 and 28. 27 is not in Annex I | isValid, get | `conv-icms-142-2018` (Annex I, segments) | official | read |
| `cest.R5` | `isValid` is true when the code passes R1, R2 and R4 and is an item in force, listed in Annexes II to XXVI. The list of items in force is a data table, not built yet (open point 1) | isValid | `conv-icms-142-2018` (Annexes II to XXVI and their amendment notes) | official | read |
| `cest.R6` | `get` returns the item for the code: the canonical code, the segment (name from Annex I), the description, the item number in the annex and the item's NCM list. It returns `none` when R5 does not hold (C-NULL-1) | get | `conv-icms-142-2018` (columns of each annex: ITEM, DESCRIÇÃO, NCM) | official | read |
| `cest.R7` | `format` returns `SS.III.SS` from a value that satisfies R1 and R3. It does not check R4 and R5 (C-SIG-2) | format | `conv-icms-142-2018` (form `01.001.00` in the annexes); C-SIG-2 | official | read |
| `cest.R8` | `parse` returns the canonical form (7 digits) of a value that satisfies R1 and R3. It does not check R4 and R5 (C-SIG-2) | parse | C-NORM-6, C-SIG-2 | convention | n/a |

## Edge cases

- `""` and `"   "`: `isValid` false; `format` and `parse` give `invalid_input` (R1); `get` gives `none`. Convention.
- `"01.001.00"`, `"0100100"` and `" 01 001 00 "`: valid (R3). All three give the canonical form `0100100`.
- `"01.001.0"` (6 digits): invalid (R1). No padding.
- `"99.999.99"`: invalid (R4). Segment 99 is not in Annex I.
- `"27.000.00"`: invalid (R4). Segment 27 is not in Annex I.
- `"15.001.00"` and `"18.001.00"`: segments 15 and 18 are in Annex I, but the archived text has no item with them. The answer depends on the data table (open point 2).
- `"01.001.0A"`: invalid (R1). A letter in place of a digit.
- `"０１.００１.００"` (full-width digits): invalid (C-NORM-4).
- A value of more than 256 characters: `isValid` false without further work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `01.001.00` | isValid | true | R1, R2, R4, R5 | official | `conv-icms-142-2018` (Annex II, item 1.0, segment 01 Autopeças) |
| `01.001.00` | get | segment `Autopeças`; description "Catalisadores em colmeia cerâmica ou metálica para conversão catalítica de gases de escape de veículos e outros catalisadores"; NCM `3815.12.10` and `3815.12.90` | R6 | official | `conv-icms-142-2018` (Annex II, item 1.0) |
| `0100100` | format | `01.001.00` | R7 | derived | canonical form of `01.001.00` |
| `0100100` | isValid | true | R3, R5 | derived | canonical form of `01.001.00` |
| `99.999.99` | isValid | false | R4 | derived | segment 99 not in Annex I |
| `01.001.0` | parse | `invalid_input` | R1 | derived | 6 digits |
| `01.001.0A` | isValid | false | R1 | derived | letter |

Round-trip properties (C-SIG-3): for every `x` where `parse(x)` succeeds, `parse(format(x)) == parse(x)` and `isValid(format(x)) == isValid(x)`.

## Open points

1. **Item data table** (R5 and R6). The archived text has about 1,054 distinct codes in 1,598 rows, with revoked and amended items. The list in force must be extracted and checked item by item. Until then `isValid` and `get` cannot be implemented safely. Next step: build the data table with the amendment notes.
2. **Segments 15 and 18.** They are in Annex I, but the archived text has no item with them. The recommendation is that `isValid` is false for them until the data table shows an item in force.
3. **NCM in the output of `get`.** The NCM appears with dots (`3815.12.10`). The canonical NCM form follows the NCM domain (`siscomex-ncm`), which has no document yet. For now the list comes out as it appears in the annex.
