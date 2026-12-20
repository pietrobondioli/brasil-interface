# Boleto (`boleto`)

> Provenance: **consensus** · Source status: **report** · Family: `payments` · Catalog: `boleto.isValid`, `boleto.format`, `boleto.parse`, `boleto.generate`, `boleto.getInfo` · Status: ship (D9)
>
> The PT-BR text is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

A boleto is a payment slip with a barcode. There are two layouts, and each has its own check digit (DV) rules:

- **Boleto bancário** (bank slip): 44-digit barcode and 47-digit linha digitável (LD, the typed line).
- **Boleto de arrecadação** (collection slip, for taxes and utilities): 44-digit barcode that starts with 8, and 48-digit LD.

`isValid` checks the shape and the DVs. It does not check whether the bank exists, the amount, the due date or the currency.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `dr-a14` | Deep research, section A14 | 2 | `reports/phase1/deep-research.txt` lines 424-453 | read | The only source for the DV rules, the factor and the layout. Bancário examples at lines 440-443, arrecadação examples at lines 449-453. Notes cited in the text: 5, 6, 17, 24 and 90. Reference list: notes 92 and 93 are the FEBRABAN PDFs. Note 17 is `unknown_url`. Note 24 is a br-validators source list, not the layout. We checked the arithmetic, not the provenance |
| `res-bcb-443-2024` | Resolução BCB 443/2024 (of 12/12/2024) | 1 | `dr-a14` lines 424-427 (note 6 is the page of Circular 3.598, not of Res. 443) | report | Revokes Circular BCB 3.598/2012 from 03/02/2025, per the report. Not read. We do not know whether it gives the algorithm |
| `bcb-cc-2926-2000` (proposed) | Carta-Circular BCB 2.926/2000 | 1 | `dr-a14` line 428 (note 90) and `sources-5` line 055 | report | Origin of the due-date factor. Only the search summary was read; the PDF was hashed, not read. Date conflict: 24/07/2000 in the report text, 25/07/2000 in note 90 and in the PDF metadata |
| `febraban-fb-0061-2021` | Convenção da Cobrança FEBRABAN FB-0061/2021 | 2 | `dr-a14` line 428 (text cites note 24; reference list note 92 is the FEBRABAN file); `sources-5` line 052 | report | Industry body, not government. Text not read ("Body not parsed"). Does not confirm the bancário DAC rule |
| `febraban-arrecadacao-v8` | Layout Padrão de Arrecadação/Recebimento FEBRABAN v8 (11/05/2026) | 2 | `dr-a14` lines 429-430 (text cites note 24; reference list note 93 is the FEBRABAN file) | report | Industry body. Text not read. The report's URL file name is "Layout - Código de Barras - Versão 8" (same file as `sources-5` line 053). See open point 5 |
| `kmee-fator-2025` (proposed) | Kmee blog, "Mudança no fator de vencimento dos boletos a partir de 22/02/2025" | 2 | `dr-a14` (note 5) | report | Only for the date the factor restarted. Read by the report, not by us |

What the sources do **not** settle: no FEBRABAN layout text was read. The DV and factor rules come from the deep research report. FEBRABAN is an industry body, not government: `sources-5` gives "No" for boleto official sources. So the provenance is `consensus`, not `official`.

Wrong citations, do not re-add:
- Report note 24 (br-validators) as the source of the arrecadação layout or of Situação 2.
- Report note 17 (`unknown_url`) as the source of the arrecadação examples or of the bancário DAC rule.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors | Doc |
|---|---|---|---|---|---|
| `boleto.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) | this document |
| `boleto.format` | format | `(value: string) -> string` (44-digit barcode to masked LD; proposed) | none | `invalid_input` | behaviour doc: later phase |
| `boleto.parse` | parse | `(value: string) -> string` (canonical 44-digit barcode; proposed, see open points 1 and 2) | none | `invalid_input` | behaviour doc: later phase |
| `boleto.generate` | generate | `(options?) -> string` | to decide (open point 9) | `invalid_argument` | behaviour doc: later phase (uses R13) |
| `boleto.getInfo` | inspect | `(value: string) -> Record` (kind, factor, value; to decide) | none | `invalid_input`, `invalid_check_digit` | behaviour doc: later phase (uses R13) |

`isValid` is in the core 40 (catalog). The other functions are not in this document; their signatures are proposals and are not approved.

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-7 and C-NORM-8 apply. C-NORM-5 does not apply: there are no letters.
- Separators (C-NORM-3): `.`, `-` and ASCII space, at any position and any number of times. The `-` only appears in the arrecadação LD, but we accept it in every form (convention, R2).
- Alphabet: ASCII digits `0`-`9`.
- Exact lengths after normalisation: 44 (barcode), 47 (bancário LD), 48 (arrecadação LD). No padding.
- Canonical form: proposed as the 44-digit barcode (open point 2).
- Display masks, as the report prints them (secondary):
  - Bancário LD: `00190.00009 01234.567897 01234.567897 6 10000000012345`. A dot after the 5th digit of fields 1 to 3; a space between fields.
  - Arrecadação LD: `84670000001-7 43590024020-9 02405000243-5 84221010811-9`. A hyphen before the DV of each block; a space between blocks.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `boleto.R1` | Forms accepted by `isValid`, after normalisation: 44 digits (barcode), 47 digits (bancário LD) or 48 digits (arrecadação LD). Any other length: `false` | isValid | `dr-a14` lines 431-453 ("44 dígitos ... 47 dígitos", "48 dígitos") | consensus | report |
| `boleto.R2` | The separators `.`, `-` and space are removed before validation, at any position. Any other character, including a letter or a non-ASCII digit, makes the value invalid | all | C-NORM-3, C-NORM-4 | convention | n/a |
| `boleto.R3` | A 44-digit barcode whose first digit is 8 is an arrecadação barcode (R7 to R11). Any other 44-digit barcode is bancário (R4 to R6). A 48-digit LD must start with 8. A 47-digit LD is bancário | isValid | `dr-a14` line 444 ("44 dígitos iniciados em 8") | consensus | report |
| `boleto.R4` | Bancário DAC (barcode position 5). See algorithm A1 and map M11-B | isValid, getInfo, generate | `dr-a14` lines 436-438 ("Módulo 11 sobre as 43 posições restantes ... dv ∈ {0, 10, 11} → 1") | consensus | report |
| `boleto.R5` | DV of each of LD fields 1, 2 and 3 of the bancário LD: mod 10. See algorithm A2 and map M10 | isValid | `dr-a14` lines 434-436 ("Módulo 10 ... dv = (10 - (s % 10)) % 10") | consensus | report |
| `boleto.R6` | Bancário LD (47 digits). Field 1 = barcode positions 1-4 and 20-24, plus DV1. Field 2 = positions 25-34, plus DV2. Field 3 = positions 35-44, plus DV3. Field 4 = position 5 (DAC). Field 5 = positions 6-19 (factor and value; not checked). To validate, rebuild the barcode, apply R4 and R5, and check field 4 against the DAC | isValid | `dr-a14` lines 436-438 (field 4 = position 5; 47 digits). The field split comes only from the printed example (lines 440-442), which this map reproduces | consensus | unconfirmed |
| `boleto.R7` | Arrecadação barcode: 44 digits. Position 1 = 8. Position 3 = identifier. Position 4 = DV geral | isValid | `dr-a14` lines 444-446 | consensus | report |
| `boleto.R8` | Identifier (position 3): 6 and 7 use mod 10 (R9 and R10); 8 and 9 use mod 11. Any other value: `false` | isValid, getInfo | `dr-a14` lines 446-448 (values 6, 7, 8, 9). Values 0 to 5: convention (open point 3) | consensus | report |
| `boleto.R9` | DV geral (position 4), computed over the 43 positions other than 4. Mod 10 (identifier 6 and 7): algorithm A3, map M10. Mod 11 (identifier 8 and 9): algorithm A4, map M11-A | isValid, getInfo, generate | `dr-a14` lines 446-448 ("DV Geral ocupa a posição 4"; "r ∈ {0, 1} → dv = 0"). The 43-position scope is reproduced by both printed examples | consensus | report |
| `boleto.R10` | Arrecadação LD: 48 digits in 4 blocks of 11 digits plus a DV. Block 1 = positions 1-11, block 2 = 12-22, block 3 = 23-33, block 4 = 34-44. Each block's DV uses the module of the identifier (R8) over the block's 11 digits. Block 1 includes position 4 | isValid | `dr-a14` lines 444-446 ("4 blocos de 11 + DV"). Module per block: reproduced by both printed examples | consensus | report |
| `boleto.R11` | Weights of the arrecadação DVs: mod 10 with weights 2 and 1; mod 11 with weights 2 to 9 cyclic from the right. These are the same weights as the bancário rules. The report does not state the arrecadação weights; the printed examples match | isValid (R9, R10) | `dr-a14` lines 449-453 (examples). No layout text read | consensus | unconfirmed |
| `boleto.R12` | `isValid` does not check: the due-date factor, the currency digit (position 4 of the bancário barcode), the bank code, the segment, the company identifier, or the Situação (1 or 2). The DVs apply the same way | isValid | Convention: the sources give no common rule for these fields. Situação 2: `dr-a14` lines 439-440 (Tier 2, not read) | convention | n/a |
| `boleto.R13` | Due-date factor (only `getInfo` and `generate`): days counted from 07/10/1997 to the due date; factor = ((days - 1000) mod 9000) + 1000. Factor was 9999 on 21/02/2025 and went back to 1000 on 22/02/2025. Origin: Carta-Circular BCB 2.926/2000. Circular BCB 3.598/2012 revoked from 03/02/2025 by Resolução BCB 443/2024. See algorithm A5 | getInfo, generate | `dr-a14` lines 431-433 and 424-427; `bcb-cc-2926-2000` (proposed); `res-bcb-443-2024`; `kmee-fator-2025` (proposed, note 5) | consensus | report |

### Algorithms and maps: boleto bancário (group A)

**A1. Bancário DAC (position 5), R4.**

1. Take the 44 digits d1 to d44 of the barcode.
2. Leave out d5 (the DAC). That leaves 43 digits, in the order d1 to d4 and d6 to d44.
3. From the right, multiply by 2, 3, 4, 5, 6, 7, 8, 9, then 2, 3 ... (cyclic weights 2 to 9).
4. s = sum of the products. r = s mod 11.
5. DAC = 11 - r. If DAC is 10 or 11 (that is, r = 1 or r = 0), DAC = 1.
6. Valid if d5 = DAC.

Map M11-B (bancário): remainder row, DAC row.

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DAC | 1 | 1 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

**A2. Bancário field DV (LD fields 1, 2 and 3), R5.**

1. Use only the data digits of the field, without its DV. Field 1 has 9 digits; fields 2 and 3 have 10.
2. From the right, multiply alternately by 2 and 1 (the rightmost digit gets 2).
3. Each product p > 9 is replaced by the sum of its digits (for p from 10 to 18, that is p - 9).
4. s = sum. r = s mod 10. DV = (10 - r) mod 10.
5. Valid if the DV is the last digit of the field.

Map M10 (used in A2 and A3): remainder row, DV row.

| r = s mod 10 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| DV | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

### Algorithms and maps: boleto de arrecadação (group B)

**A3. Arrecadação DV geral (position 4), mod 10 (identifier 6 and 7), R9.**

1. Take the 43 barcode positions other than 4 (positions 1-3 and 5-44).
2. From the right, multiply alternately by 2 and 1. A product > 9 is replaced by the sum of its digits.
3. s = sum. r = s mod 10. DV = (10 - r) mod 10.
4. Valid if the DV equals position 4.

Uses map M10 (above).

**A4. Arrecadação DV geral, mod 11 (identifier 8 and 9), R9.**

1. Take the 43 positions other than 4.
2. From the right, multiply by 2, 3, ..., 9, then start again at 2 (cyclic weights 2 to 9).
3. s = sum. r = s mod 11.
4. DV = 0 if r = 0 or r = 1; otherwise DV = 11 - r.
5. Valid if the DV equals position 4.

Map M11-A (arrecadação): remainder row, DV row.

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DV | 0 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

The two mod 11 maps (M11-B and M11-A) differ only at r = 0 and r = 1: the bancário gives 1 and the arrecadação gives 0. Do not reuse one routine for both.

**A5. Due-date factor (only `getInfo` and `generate`), R13.**

1. days = number of days from 07/10/1997 to the due date.
2. factor = ((days - 1000) mod 9000) + 1000. The result is between 1000 and 9999.
3. The factor repeats every 9000 days (about 24.6 years). Without a reference date it does not give the date (open point 9).

**A6. Bancário LD to barcode (field map), R6.**

Input: 47 digits L1 to L47, without separators.

1. Field 1 = L1 to L10 (L10 is DV1). Field 2 = L11 to L21 (L21 is DV2). Field 3 = L22 to L32 (L32 is DV3). Field 4 = L33 (DAC). Field 5 = L34 to L47.
2. Barcode = L1 to L4, L33, L34 to L47, L5 to L9, L11 to L20, L22 to L31. In barcode order: positions 1-4, 5 (DAC), 6-19, 20-24, 25-34, 35-44.
3. Apply R4 to the rebuilt barcode, and check R5 on fields 1 to 3.

**A7. Arrecadação LD to barcode, R10.**

1. Input: 48 digits. Block k = 12 digits: 11 data digits and 1 DV. Blocks 1 to 4.
2. Barcode = the 11 data digits of each block, in order (44 digits).
3. Check each block's DV with the module of the identifier (position 3, R8), and check R9 on the barcode.

### Edge cases

- `""` and `"   "`: `false` (R1). Convention.
- `"00196.100000000123450000001234567890123456789"`: a dot inside the barcode. Accepted as if there were no dot (R2). Convention.
- Bancário LD with `-` in place of `.` (for example `00190-00009 ...`): accepted (R2). Convention.
- Letters, upper or lower case: `false` (R2).
- Full-width digits (for example `０`): `false` (C-NORM-4).
- 43, 46, 49 or 50 digits: `false` (R1).
- 44 zeros: `false`. r = 0, expected DAC 1, position 5 is 0 (R4).
- 44 eights: `false`. First digit 8, identifier 8 (mod 11). Expected DV geral 5, position 4 is 8 (R9).
- A barcode starting with 8 with identifier 0 to 5: `false` (R8; convention until a source says otherwise).
- A 48-digit LD that does not start with 8: `false` (R3).
- A bancário LD with one wrong field DV: `false` (R5). The barcode rebuilt from it passes R4 and R5. See open point 1.
- Bancário DAC with r = 0 (gives 1) and with r = 1 (also gives 1): see examples.
- Factor 0000 (no due date) and Situação 2 (currency 0): `isValid` accepts them if the DVs match (R12). See open point 11.
- More than 256 characters: `false` (C-NORM-8).

## Examples

All examples were checked with `python3 -I`. Rows marked "derived" are our own calculations from the rules above; they are not a source.

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `00196100000000123450000001234567890123456789` | isValid | true | R1, R3, R4 (DAC 6) | secondary | `dr-a14` lines 440-443 (printed) |
| `00190.00009 01234.567897 01234.567897 6 10000000012345` | isValid | true | R1, R2, R5, R6 | secondary | `dr-a14` lines 440-442 (printed LD of the barcode above); fields: DV1 9, DV2 7, DV3 7, DAC 6 |
| `00190000090123456789701234567897610000000012345` | isValid | true | R1, R2 (no mask) | convention | C-NORM-3 |
| `34191999900000000001091234567851234567890000` | isValid | true | R4 (r = 0, DAC 1) | secondary | `dr-a14` lines 442-443 (printed, "caso r=0 → DAC=1") |
| `00191100000000123450000001234567890123456787` | isValid | true | R4 (r = 1, DAC 1) | derived | Our calculation: position 44 chosen to give r = 1 |
| `00190.00009 01234.567897 01234.567871 1 10000000012345` | isValid | true | R5, R6 | derived | LD of the example above |
| `00197100000000123450000001234567890123456789` | isValid | false | R4 (DAC 7, expected 6) | derived | Printed example with the DAC changed |
| `00190.00009 01234.567898 01234.567897 6 10000000012345` | isValid | false | R5 (DV2 8, expected 7) | derived | Printed LD with only DV2 changed |
| `00000000000000000000000000000000000000000000` | isValid | false | R4 (expected DAC 1, is 0) | derived | 44 zeros |
| `84670000001435900240200240500024384221010811` | isValid | true | R7, R8 (id 6), R9 (DV 7), R10 | secondary | `dr-a14` lines 449-451 (printed) |
| `84670000001-7 43590024020-9 02405000243-5 84221010811-9` | isValid | true | R10, R11 | secondary | `dr-a14` lines 451-452 (printed LD) |
| `85880000002500000642026122000000000000123456` | isValid | true | R7, R8 (id 8), R9 (mod 11, DV 8) | secondary | `dr-a14` lines 451-453 (printed; note 17, `unknown_url`) |
| `85880000002-4 50000064202-0 61220000000-6 00000123456-0` | isValid | true | R10, R11 | secondary | `dr-a14` lines 452-453 (printed LD) |
| `84750000001435900240200240500024384221010811` | isValid | true | R8 (id 7, mod 10), R9 | derived | Id 6 example with id 7 and DV geral recalculated |
| `85960000002500000642026122000000000000123456` | isValid | true | R8 (id 9, mod 11), R9 | derived | Id 8 example with id 9 and DV geral recalculated |
| `85800005002500000642026122000000000000123456` | isValid | true | R9 (mod 11, r = 0, DV 0) | derived | Our calculation: positions 5-8 chosen to give r = 0 |
| `85800007002500000642026122000000000000123456` | isValid | true | R9 (mod 11, r = 1, DV 0) | derived | Our calculation: positions 5-8 chosen to give r = 1 |
| `84370000001435900240200240500024384221010811` | isValid | false | R8 (id 3, outside 6 to 9) | derived | Id 6 example with identifier 3 |
| `84670000001-7 43590024020-9 02405000243-6 84221010811-9` | isValid | false | R10 (block 3 DV) | derived | Printed LD with only the block 3 DV changed |
| `21/02/2025` (date) gives factor 9999 | getInfo, generate | 9999 | R13 | secondary | `dr-a14` lines 431-433 (printed) |
| `22/02/2025` (date) gives factor 1000 | getInfo, generate | 1000 | R13 | secondary | `dr-a14` lines 431-433 (printed) |
| `20/12/2026` (date) gives factor 1666 | getInfo, generate | 1666 | R13 | secondary | `dr-a14` line 433 (printed) |
| `20/01/2027` (date) gives factor 1697 | getInfo, generate | 1697 | R13 | secondary | `dr-a14` line 433 (printed) |

Round trip (C-SIG-3): holds for the forms where `parse` succeeds. See open point 1: an LD with a wrong field DV does not pass.

## Open points

1. **Conflict with C-SIG-3 on LD forms (Pietro decides).** A bancário or arrecadação LD with a wrong field DV becomes a barcode that passes `isValid` if `parse` only checks shape (C-SIG-2). Then `isValid(x) == isValid(parse(x))` fails. Two options: (a) `parse` accepts an LD, checks its field DVs, and returns `invalid_input` when they fail (an exception to C-SIG-2 for this domain only); (b) `parse` accepts only the 44-digit barcode and returns `invalid_input` for an LD (the property then holds wherever `parse` succeeds). I recommend (b): it keeps C-SIG-2. No convention was changed.
2. **Canonical form (Pietro decides).** Proposed: the 44-digit barcode. Alternative: the bancário or arrecadação LD, which needs the field DVs to be computed.
3. **Identifiers 0 to 5 and first digit 8.** The report gives only 6, 7, 8 and 9. We reject 0 to 5 by convention. Confirm in the arrecadação layout. Also: dispatching on a first digit of 8 assumes no bank code (COMPE, 3 digits) starts with 8. Confirm in `ParticipantesSTR.csv` (`bcb-participantes-str`, read in Phase 1, not in this repository).
4. **Arrecadação weights (R11).** The report does not state the arrecadação weights. We use the bancário weights, and the two printed examples match. Needs the layout text (`febraban-arrecadacao-v8`, not read).
5. **Which document is the arrecadação layout.** `febraban-arrecadacao-v8` has no URL in `sources.json`. The report's text cites note 24 for this layout, but its reference list gives the FEBRABAN file at note 93: "Layout - Código de Barras - Versão 8 - 11_05_2026", the same file as `sources-5` line 053. Confirm it is the arrecadação layout and not the bancário barcode layout. Note 24 is not a source for this layout.
6. **Bancário layout text.** `febraban-fb-0061-2021` was not read (`sources-5` line 052). The bancário rules rest on `dr-a14` alone. The field map (R6) has only the printed example as evidence.
7. **Date of Carta-Circular 2.926/2000.** 24/07/2000 in the report text (line 428) and in the search summary; 25/07/2000 in note 90 and in the PDF metadata. Add `bcb-cc-2926-2000` to `sources.json` after reading the PDF.
8. **Examples without a reachable source.** Report note 17 (`unknown_url`) is the cited source for the DAC rule and for the arrecadação examples. Those examples are `secondary` only because the report prints them. We need a copy of the layout to confirm them.
9. **Factor and getInfo (later phase).** The factor repeats every 9000 days (about 24.6 years), so it does not give one date. `getInfo` needs a reference date or returns only the factor. Also open: factor 0000 (no due date), dates before 07/10/1997, and the options of `generate`. None of these is in the sources.
10. **Source for the factor restart.** Besides the report text, the 22/02/2025 date appears only in the Kmee blog (note 5). Propose `kmee-fator-2025` in `sources.json` as Tier 2, status report.
11. **Situação 2.** The report (Tier 2, note 24) says Situação 2 uses code 988, currency 0 and an 8-digit ISPB in field 5. Not read. `isValid` stays the same only if the Situação 2 DVs are the same, and the report does not say so. Confirm.
12. **D9 "5/5".** The report's count covers the factor (3 examples) and the bancário DAC (2 examples). It does not cover the LD forms or the arrecadação. The arrecadação examples were not in `deep-research-vectors.py`.
