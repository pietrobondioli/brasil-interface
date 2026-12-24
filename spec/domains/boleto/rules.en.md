# Boleto (`boleto`)

> Catalog (generated, do not edit): family `payments` · `boleto.format` (consensus, unconfirmed), `boleto.generate` (consensus, cited), `boleto.getInfo` (consensus, unconfirmed), `boleto.isValid` (consensus, unconfirmed), `boleto.parse` (consensus, read)
>
> The PT-BR text is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

A boleto is a payment slip with a barcode. There are two kinds, and each has its own check digit (DV) rules:

- **Boleto bancário** (bank slip): 44-digit barcode and 47-digit linha digitável (LD, the typed line).
- **Boleto de arrecadação** (collection slip, for taxes and utilities): 44-digit barcode that starts with 8, and 48-digit LD.

`isValid` checks the form and the DVs. `parse` returns the 44-digit barcode. `getInfo` reads the fields of a valid slip (see "getInfo return fields"). No function checks whether the bank exists, whether the amount is owed, or whether the currency is the expected one.

`format` (R24, R25) and `generate` (R26) are specified here. Both are written from the layouts already in the rules below.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `dr-a14` | Secondary research compilation (Dec 2026), A14 boleto | 2 | Section A14 | read | Source of the factor formula and of some printed examples (bancário and arrecadação). Used where the texts we read do not cover the rule (the factor cycle). We checked the arithmetic of the examples, not their provenance. Note 17 is `unknown_url`. |
| `bcb-cc-2926-2000` | Carta-Circular BCB 2.926/2000 | 1 | Text read: pages 1 to 4 | read | Read: factor "0000" = no due date (page 1, item 2); LD fields and barcode positions (pages 2 to 4); mod 11 DAC with remainders 0, 10 and 1 giving DAC 1 (page 4, note 1). Date in the text: 24/07/2000. Does not give the base date or the factor formula. We do not know whether it is still in force (Res. 443 does not cite it). |
| `res-bcb-443-2024` | Resolução BCB 443/2024 (of 12/12/2024) | 1 | Text read (JSON of the norm) | read | Read: revokes Circulares BCB 3.598/2012, 3.656/2013 and 3.956/2019 from 03/02/2025. Does not cover the factor or the DVs. |
| `febraban-fb-0061-2021` | Convenção da Cobrança FEBRABAN FB-0061/2021 | 2 | Annex V, item 2.3.4: pages 35 to 37 | read | Read: LD fields; mod 10 DV (fields 1 to 3) and mod 11 (field 4); currency 9 (real); Situação 2 with code 988, currency 0 and ISPB in field 5. Field 5 sends the factor to "anexo VI", but the annex VI in the text we read (page 38) covers returns, not the factor. Industry body, not government. |
| `febraban-arrecadacao-v8` | Layout Padrão de Arrecadação/Recebimento FEBRABAN, version 08 (in force 01/06/2026) | 2 | Pages 1 to 17 | read | Read: product 8, segments, identifiers 6 to 9, barcode fields, the mod 10 and mod 11 DV weights and maps, and the worked examples (sums 139 and 705). Item 03 E says "código de moeda" for the block module; we read it as the identifier in position 3. Industry body, not government. |
| `kmee-fator-2025` | Kmee blog, "Mudança no fator de vencimento dos boletos a partir de 22/02/2025" | 2 | Text read | read | Read: factor 9999 on 21/02/2025 and restart at 1000 on 22/02/2025. Secondary source; confirms only the restart date. |

What the sources **do not** settle:
- The factor formula (base date 07/10/1997 and a 9000-day cycle) is not in any text we read. It comes from the compilation (`dr-a14`); the Kmee blog confirms only the restart dates.
- The decimal places of the arrecadação value (R22).

FEBRABAN is an industry body, not government: the provenance of the layout rules is `consensus` (DEC-21, DEC-51). Only the rules that the Carta-Circular and the Resolução we read state in their text are `official`.

Not sources for these rules:
- Note 24 of the compilation (br-validators) as the source of the arrecadação layout or of Situação 2. The source is the text we read for each layout.
- Note 17 of the compilation (`unknown_url`) as the source of the printed examples. The `dr-a14` examples stay `secondary` only because the compilation prints them.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors | Doc |
|---|---|---|---|---|---|
| `boleto.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) | this document |
| `boleto.format` | format | `(value: string) -> string` (44-digit barcode to masked LD, R24, R25) | none | `invalid_input` (R24) |
| `boleto.parse` | parse | `(value: string) -> string` (canonical 44-digit barcode; barcode only, DEC-47) | none | `invalid_input` | this document (R15) |
| `boleto.generate` | generate | `(options?) -> string` | `formatted: bool = false` (R26) | `invalid_argument` (bad option only) |
| `boleto.getInfo` | inspect | `(value: string, options?) -> BoletoInfo` | `asOf` (ISO date, R23) | `invalid_input`, `invalid_check_digit`, `invalid_argument`, `unsupported` | this document |

`isValid` is in brazilian-utils' core 40 (catalog). `getInfo` accepts an LD and a barcode, as `isValid` does (C-SIG-6). `parse` accepts the barcode only (DEC-47).

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-7 and C-NORM-8 apply. C-NORM-5 does not apply: there are no letters.
- Separators (C-NORM-3): `.`, `-` and ASCII space, at any position and any number of times. The `-` only appears in the arrecadação LD, but we accept it in every form (convention, R2).
- Alphabet: ASCII digits `0`-`9`.
- Exact lengths after normalisation: 44 (barcode), 47 (bancário LD), 48 (arrecadação LD). `isValid` and `getInfo` accept all three. `parse` accepts only 44 (R15).
- Canonical form: the 44-digit barcode (DEC-47).
- Display masks, as the printed text shows them (secondary):
  - Bancário LD: `00190.00009 01234.567897 01234.567897 6 10000000012345`. A dot after the 5th digit of fields 1 to 3; a space between fields.
  - Arrecadação LD: `84670000001-7 43590024020-9 02405000243-5 84221010811-9`. A hyphen before the DV of each block; a space between blocks.

## getInfo return fields

`getInfo` returns a `BoletoInfo` record. A field with no value for the type is `null`. Positions are those of the 44-digit barcode (an LD is rebuilt first, A6 and A7).

| Field | `bancario` | `arrecadacao` |
|---|---|---|
| `type` | `bancario` | `arrecadacao` |
| `bankCode` | positions 1 to 3 | `null` |
| `currency` | position 4 (9 is real) | `null` |
| `dueDate` | factor (positions 6 to 9) by R13, R18 and R19; `null` if the factor is 0000 | `null` (the date the free field may carry is not read) |
| `amount` | positions 10 to 19, decimal string with 2 places; zeros give `"0.00"` | positions 5 to 15 for identifier 6 and 8 (R22); `null` for 7 and 9 |
| `freeField` | positions 20 to 44 | positions 20 to 44 (24 to 44 for segment 6) |
| `segment` | `null` | position 2 |
| `valueType` | `null` | position 3 (identifier, R8) |
| `reference` | `null` | positions 5 to 15 for identifier 7 and 9; `null` for 6 and 8 |
| `companyId` | `null` | positions 16 to 19 (16 to 23 for segment 6, numeric CNPJ) |

Situação 2 (bank code 988) gives `unsupported` in `getInfo` (R17, open point 11).

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `boleto.R1` | Forms accepted by `isValid`, after normalisation: 44 digits (barcode), 47 (bancário LD) or 48 (arrecadação LD). Any other length: `false`. | isValid, parse | `febraban-fb-0061-2021` [page 36], campos 1 a 5 (47 dígitos); `febraban-arrecadacao-v8` [page 5], itens B e E (44 dados; 4 blocos de 11 + DV); `bcb-cc-2926-2000` [page 4], leiaute (posições 1 a 44) | consensus | read |
| `boleto.R2` | The separators `.`, `-` and space are removed before validation, at any position and count. Any other character, including a letter or a non-ASCII digit, makes the value invalid. | isValid | convenção (C-NORM, DEC-47) | convention | n/a |
| `boleto.R3` | First digit of a 44-digit barcode: 8 is arrecadação (R7 to R11); any other digit is bancário (R4 to R6). A 48-digit LD must start with 8. A 47-digit LD that starts with 8 is `false`: no bancário barcode starts with 8 (open point 3). Other 47-digit LDs are bancário. | isValid, getInfo | `febraban-arrecadacao-v8` [page 6], campo 1 (identificação do produto, constante 8); `febraban-fb-0061-2021` [page 36], LD de 47 dígitos (bancário); `bcb-cc-2926-2000` [page 4], leiaute bancário | consensus | read |
| `boleto.R4` | Bancário DAC (barcode position 5): modulus 11 over positions 1 to 4 and 6 to 44, weights 2 to 9 cyclic from the right. Remainder 0, 1 or 10 gives DAC 1; otherwise DAC = 11 - remainder. See algorithm A1 and map M11-B. | isValid | `bcb-cc-2926-2000` [page 4], nota 1 do leiaute ("módulo 11, de 2 a 9 ... restos 0, 10 ou 1"); `febraban-fb-0061-2021` [page 36], campo 4 (DV pelo módulo 11) | official | read |
| `boleto.R5` | Check digit of each of LD fields 1, 2 and 3 of the bancário LD: modulus 10, weights 2 and 1 alternating from the right; a product above 9 is summed by its digits. See algorithm A2 and map M10. | isValid | `febraban-fb-0061-2021` [page 36], campos 1 a 3 (DV pelo módulo 10); `febraban-arrecadacao-v8` [page 14], pesos 2 e 1 e soma dos dígitos (mesmo cálculo) | consensus | read |
| `boleto.R6` | Bancário LD (47 digits). Field 1 = barcode positions 1 to 4 and 20 to 24, plus DV1. Field 2 = positions 25 to 34, plus DV2. Field 3 = positions 35 to 44, plus DV3. Field 4 = position 5 (DAC). Field 5 = positions 6 to 19 (factor and value). To validate, rebuild the barcode (A6) and check R4; field 4 must be the DAC. | isValid | `bcb-cc-2926-2000` [pages 2 and 3], campos 1 a 5 do leiaute; `febraban-fb-0061-2021` [page 36], campos 1 a 5 | official | read |
| `boleto.R7` | Arrecadação barcode (44 digits): position 1 = 8 (product); position 2 = segment; position 3 = value identifier (R8); position 4 = general DV (R9); positions 5 to 15 = value or reference; positions 16 to 44 = company and free field (R21). | isValid | `febraban-arrecadacao-v8` [pages 5 a 8], itens 05 e 08 (posições 1 a 4) | consensus | read |
| `boleto.R8` | Value identifier (position 3): 6 (effective value, module 10 DV) and 7 (currency amount or reference, module 10) use mod 10; 8 (effective value, module 11 DV) and 9 (currency amount or reference, module 11) use mod 11. Any other value, including 0 to 5: `false` (convention, open point 3). | isValid | `febraban-arrecadacao-v8` [page 7], identificador de valor efetivo ou referência (6, 7, 8 e 9) | consensus | read |
| `boleto.R9` | General DV (position 4), computed over the 43 positions other than 4. Module 10 (identifier 6 and 7): algorithm A3, map M10. Module 11 (identifier 8 and 9): algorithm A4, map M11-A. Remainder 0 or 1 gives DV 0; remainder 10 gives DV 1. In the 48-digit LD, the same check applies to the rebuilt barcode (A7). | isValid | `febraban-arrecadacao-v8` [pages 14 e 15], itens 07 e 08 (módulo 10, exemplo com soma 139); `febraban-arrecadacao-v8` [pages 16 e 17], itens 09 e 10 (módulo 11: "resto 0 ou 1 ... 0 ... resto 10 ... 1"; exemplo com soma 705) | consensus | read |
| `boleto.R10` | Arrecadação LD (48 digits): 4 blocks of 11 digits, each followed by a DV. Block 1 = barcode positions 1 to 11 (includes position 4), block 2 = 12 to 22, block 3 = 23 to 33, block 4 = 34 to 44. Each block's DV uses the module of the identifier (R8): 6 and 7 module 10; 8 and 9 module 11. Also check R9 on the rebuilt barcode (A7). | isValid | `febraban-arrecadacao-v8` [page 5], item E (campos de 11 posições + DV, módulo 10 ou 11 conforme o código de moeda); `dr-a14` seção A14, exemplos impressos das LDs de arrecadação | consensus | read |
| `boleto.R11` | Weights of the arrecadação DVs. General DV (R9): weights 2 and 1 (module 10) and 2 to 9 cyclic from the right (module 11), as in the layout. Block DVs (R10): the same weights and map; the layout only says "module 10 or 11", and the printed LD examples match. Unconfirmed: remainder 10 in a block (no printed example). | isValid | `febraban-arrecadacao-v8` [pages 14 e 16], pesos do DV geral; `dr-a14` seção A14, LDs impressas (8 blocos: 4 de módulo 10 e 4 de módulo 11); `febraban-arrecadacao-v8` [page 5], item E: pesos dos blocos não dados | consensus | unconfirmed |
| `boleto.R12` | `isValid` does not check: the due-date factor, the currency (position 4 of the bancário), the bank code, the segment (position 2 of the arrecadação; the layout defines 1 to 7 and 9), the company identifier, or the Situação (1 or 2). In Situação 2 (bank code 988) the DVs apply the same way. See open points 9 and 11. | isValid | `febraban-fb-0061-2021` [pages 35 e 36], Situação 2: código 988, moeda 0, DVs dos campos 1 a 4 iguais | convention | read |
| `boleto.R13` | Due-date factor (getInfo only): days from 07/10/1997 to the due date; factor = ((days - 1000) mod 9000) + 1000, between 1000 and 9999. Factor 9999 on 21/02/2025; back to 1000 on 22/02/2025. Origin: Carta-Circular BCB 2.926/2000 (the text we read creates the field, but does not give the base date or the formula). Circular BCB 3.598/2012 revoked from 03/02/2025 by Resolução BCB 443/2024. See algorithm A5. | getInfo | `dr-a14` seção A14, fórmula e exemplos (20/12/2026 → 1666; 20/01/2027 → 1697); `kmee-fator-2025` nota 5, data do reinício (22/02/2025); `bcb-cc-2926-2000` [page 3], campo 6 a 9 (fator) no leiaute; `res-bcb-443-2024` texto lido: revoga Circular 3.598/2012 a partir de 3/2/2025 | consensus | cited |
| `boleto.R14` | getInfo needs a value that `isValid` accepts (C-SIG-6). A wrong form (length, character, a 48-digit LD without 8, identifier outside 6 to 9, factor outside 1000 to 9999 and 0000) gives `invalid_input`. A wrong check digit gives `invalid_check_digit`. Situação 2 gives `unsupported` (R17). | getInfo | convenção (C-NORM, DEC-47) | convention | n/a |
| `boleto.R15` | `parse` takes the barcode only: 44 digits after normalisation. A 47- or 48-digit LD gives `invalid_input` (DEC-47). `parse` does not check DVs (C-SIG-2). See open point 1. | parse | convenção (C-NORM, DEC-47) | convention | n/a |
| `boleto.R16` | Bancário fields (getInfo): bank = positions 1 to 3; currency = position 4 (9 is real); value = positions 10 to 19, 10 digits in cents, given as a decimal string with 2 places ('123.45'); zeros are '0.00' (no value on the barcode); free field = positions 20 to 44, as text. | getInfo | `bcb-cc-2926-2000` [page 4], leiaute (posições 01-03, 04, 10-19 V99, 20-44); [page 3], zeros sem valor | official | read |
| `boleto.R17` | Situação 2 (bank code 988, currency 0, ISPB in field 5 of the LD): `getInfo` gives `unsupported`, because the output for this situation is not decided (pending decision DEC-85). `isValid` accepts it when the DVs match (R12). | getInfo | `febraban-fb-0061-2021` [pages 35 e 36], Situação 2 e campo 5 (ISPB com zeros à esquerda) | convention | read |
| `boleto.R18` | Factor 0000: the barcode has no due date. `dueDate` = `null`. `asOf` is still validated but does not change the result. | getInfo | `bcb-cc-2926-2000` [page 1], item 2 ("0000" no fator = código de barras sem fator) | official | read |
| `boleto.R19` | Date of the factor (getInfo, with optional `asOf`). A factor repeats every 9000 days. With `asOf`: the date with this factor in (asOf - 4500 days, asOf + 4500 days]. Without `asOf`: the date with this factor in [22/02/2025, 22/02/2025 + 9000 days), the start of the last cycle cited. If the date falls outside years 0001 to 9999, `invalid_argument`. Pending decision DEC-85. | getInfo | `dr-a14` seção A14, ciclo de 9000 dias e reinício de 22/02/2025 | convention | cited |
| `boleto.R20` | Factor between 0001 and 0999: `invalid_input`. The R13 formula gives only 1000 to 9999, and 0000 means no date (R18). Our convention; the sources do not say what to do with these values. | getInfo | `dr-a14` seção A14, fórmula do fator (1000 a 9999) | convention | cited |
| `boleto.R21` | Arrecadação fields (getInfo): segment = position 2; identifier = position 3; company = positions 16 to 19 (4 characters) or, for segment 6 (numeric CNPJ), positions 16 to 23 (8 digits); free field = positions 20 to 44, or 24 to 44 for segment 6. Value (identifier 6 and 8) or reference (7 and 9) = positions 5 to 15. The free field is returned raw; a due date it may carry is not read. | getInfo | `febraban-arrecadacao-v8` [pages 6 a 8], itens 05 (identificação do segmento, campos 16 a 44) e 08 | consensus | read |
| `boleto.R22` | Arrecadação value (identifier 6 and 8): 11 positions, given as a decimal string with 2 places ('143.59'). The layout says "em reais" and 11 positions, but does not say how many decimal places. Unconfirmed (open point 4). | getInfo | `febraban-arrecadacao-v8` [page 5], item E ("em reais"; 11 posições) | consensus | unconfirmed |
| `boleto.R23` | Option `asOf` (ISO date `YYYY-MM-DD`). A date that does not exist or has the wrong form: `invalid_argument` (C-OPT-2). Unknown option: `invalid_argument` (C-OPT-1). Options are checked before the value. | getInfo | convenção (C-NORM, DEC-47) | convention | n/a |
| `boleto.R24` | `format` takes the 44-digit barcode after R2. A 47- or 48-digit LD raises `invalid_input` (R15). It checks the shape only, not the DVs (C-SIG-2). A bancário barcode (first digit not 8) gives the 47-digit LD of R25; an arrecadação barcode (first digit 8) gives the 48-digit LD of four blocks, each with the DV of R10 and R11 (module from the identifier, R8) | format | `febraban-fb-0061-2021` annex V item 2.3.4 (fields and DVs, read); `febraban-arrecadacao-v8` pages 5 and 14-16 (read); C-SIG-2 | consensus | unconfirmed |
| `boleto.R25` | Mask of the bancário LD: `AAAAA.AAAAA BBBBB.BBBBBB CCCCC.CCCCCC D EEEEEEEEEEEEEE`. Fields 1 to 3 are the bancário fields of R6 with their DVs, and a dot after the 5th digit; field 4 is barcode position 5 (the DAC); field 5 is barcode positions 6 to 19 (factor and value). Mask of the arrecadação LD: each 11-digit block, a hyphen, its DV, and one space between blocks (`84670000001-7 43590024020-9 02405000243-5 84221010811-9`) | format, generate | `dr-a14` section A14 (printed LDs, secondary); R6; R10 | consensus | cited |
| `boleto.R26` | `generate` returns a random 44-digit bancário barcode: bank code (3 digits), currency 9, factor (4 digits) and value (10 digits) random, free field (25 digits) random. The first digit is not 8. The DAC (R4) is computed. With `formatted: true` it returns the LD of R25. Test data only (C-SIG-5). Option `formatted` (default `false`) | generate | R4 (DAC); C-SIG-5; C-SIG-8 (generate is the only randomness) | convention | - |

## Algorithms and maps

The algorithms use the positions of the 44-digit barcode (d1 to d44). "From the right" starts at d44.

**A1. Bancário DAC (position 5), R4.**

1. Take the 43 positions d1 to d4 and d6 to d44. Leave out d5 (the DAC).
2. From the right, multiply by 2, 3, 4, 5, 6, 7, 8, 9 and start again at 2 (cyclic weights 2 to 9).
3. s = sum of the products. r = s mod 11.
4. DAC = 11 - r. If the result is 10 or 11 (r = 1 or r = 0), DAC = 1. Remainder 10 gives DAC 1 by the same formula. (The Carta-Circular: "restos 0, 10 ou 1" give DV 1, page 4.)
5. Valid if d5 = DAC.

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

**A3. Arrecadação general DV (position 4), module 10 (identifier 6 and 7), R9.**

1. Take the 43 barcode positions other than 4 (positions 1 to 3 and 5 to 44).
2. From the right, multiply alternately by 2 and 1. A product > 9 is replaced by the sum of its digits.
3. s = sum. r = s mod 10. DV = (10 - r) mod 10.
4. Valid if the DV equals position 4. Checked against the text we read (page 15): sum 139, remainder 9, DV 1.

Uses map M10.

**A4. Arrecadação general DV, module 11 (identifier 8 and 9), R9.**

1. Take the 43 positions other than 4.
2. From the right, multiply by 2, 3, ..., 9 and start again at 2 (cyclic weights 2 to 9).
3. s = sum. r = s mod 11.
4. DV = 0 if r = 0 or r = 1; if r = 10, DV = 1; otherwise DV = 11 - r. (Text we read, page 17: "resto 0 ou 1 ... 0"; "quando for 10 ... 1".)
5. Valid if the DV equals position 4. Checked against the text we read (page 17): sum 705, remainder 1, DV 0.

Map M11-A (arrecadação): remainder row, DV row.

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DV | 0 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

The two mod 11 maps (M11-B and M11-A) differ at r = 0 and r = 1: the bancário gives 1 and the arrecadação gives 0. Do not reuse one routine for both.

**A5. Due-date factor and date (getInfo), R13, R18, R19 and R20.**

1. Factor 0000: no due date (R18). A factor outside 1000 to 9999 (and not 0000): `invalid_input` (R20).
2. A factor f between 1000 and 9999 repeats every 9000 days. Days counted from 07/10/1997 to the due date: factor = ((days - 1000) mod 9000) + 1000 (R13, source `dr-a14`).
3. With `asOf`: the date is the only one with factor f in (asOf - 4500 days, asOf + 4500 days].
4. Without `asOf`: the date is the only one with factor f in [22/02/2025, 22/02/2025 + 9000 days). It is the cycle that starts at the last restart cited.
5. Examples: 21/02/2025 gives 9999; 22/02/2025 gives 1000; 20/12/2026 gives 1666; 20/01/2027 gives 1697 (`dr-a14`, checked by script).

**A6. Bancário LD to barcode, R6.**

Input: 47 digits L1 to L47, without separators.

1. Field 1 = L1 to L10 (L10 is DV1). Field 2 = L11 to L21 (L21 is DV2). Field 3 = L22 to L32 (L32 is DV3). Field 4 = L33 (DAC). Field 5 = L34 to L47.
2. Barcode = L1 to L4, L33, L34 to L47, L5 to L9, L11 to L20, L22 to L31. In barcode order: positions 1-4, 5 (DAC), 6-19, 20-24, 25-34, 35-44.
3. Check DV1, DV2 and DV3 (A2) and the DAC (A1) on the rebuilt barcode.

**A7. Arrecadação LD to barcode, R10.**

1. Input: 48 digits. Block k = 12 digits: 11 data digits and 1 DV. Blocks 1 to 4.
2. Barcode = the 11 data digits of each block, in order (44 digits).
3. Check each block's DV with the module of the identifier (position 3, R8; same weights and map as the general DV, R11), and check R9 on the rebuilt barcode.

### Edge cases

- `""` and `"   "`: `false` (R1). `parse` gives `invalid_input`.
- `"00196.100000000123450000001234567890123456789"`: a dot inside the barcode. Accepted as if there were no dot (R2). Convention.
- Bancário LD with `-` in place of `.`: accepted (R2). Convention.
- Letters, upper or lower case: `false` (R2).
- Full-width digits (for example `０`): `false` (C-NORM-4).
- 43, 46, 49 or 50 digits: `false` (R1).
- 44 zeros: `false`. r = 0, expected DAC 1, position 5 is 0 (R4).
- 44 eights: `false`. First digit 8, identifier 8 (mod 11). Expected DV geral 5, position 4 is 8 (R9).
- A barcode starting with 8 with identifier 0 to 5: `false` (R8; convention, open point 3).
- A 48-digit LD that does not start with 8: `false` (R3).
- A 47-digit LD that starts with 8: `false` (R3; a fix in this review: no bancário barcode starts with 8).
- A bancário LD with one wrong field DV: `false` (R5). Open point 1 covers `parse`.
- Situação 2 (code 988, currency 0): `isValid` accepts if the DVs match (R12); `getInfo` gives `unsupported` (R17).
- Factor 0000: `isValid` accepts if the DVs match; `getInfo` gives `dueDate` `null` (R18).
- Factor between 0001 and 0999: `isValid` accepts (R12); `getInfo` gives `invalid_input` (R20).
- Zero amount: `getInfo` gives `"0.00"` (R16).
- `asOf` with a date that does not exist or a wrong form: `invalid_argument` (R23).
- `asOf` near year 1 or year 9999 that puts the date outside years 0001 to 9999: `invalid_argument` (R19).
- Unknown option: `invalid_argument` (C-OPT-1).
- More than 256 characters: `false` (C-NORM-8).

## Examples

All examples were checked by a script independent of this text (the vectors are in `contract.json`, field `cases`). Rows marked "derived" are our own calculations from the rules above; they are not a source. The `dr-a14` examples are printed in that compilation. The table below is the same as the one in `contract.json`.

| Input | Function | Result | Rules | Case kind | Source |
|---|---|---|---|---|---|
| `00196100000000123450000001234567890123456789` | isValid | `true` | R3, R4 | secondary | `dr-a14` (seção A14, código de barras bancário impresso (DAC 6)) |
| `00190.00009 01234.567897 01234.567897 6 10000000012345` | isValid | `true` | R5, R6 | secondary, masked | `dr-a14` (seção A14, linha digitável impressa do mesmo exemplo) |
| `00190000090123456789701234567897610000000012345` | isValid | `true` | R6 | derived | derived from `boleto.R6` |
| `34191999900000000001091234567851234567890000` | isValid | `true` | R4 | secondary | `dr-a14` (seção A14, "caso r=0 → DAC=1") |
| `00191100000000123450000001234567890123456787` | isValid | `true` | R4 | derived | derived from `boleto.R4` |
| `00191100000000123450123456789012345678901204` | isValid | `true` | R4 | derived | derived from `boleto.R4` |
| `00197100000000123450000001234567890123456789` | isValid | `false` | R4 | derived | derived from `boleto.R4` |
| `00000000000000000000000000000000000000000000` | isValid | `false` | R4 | derived | derived from `boleto.R4` |
| `00190000080123456789701234567897610000000012345` | isValid | `false` | R5 | derived | derived from `boleto.R5` |
| `00190000090123456789801234567897610000000012345` | isValid | `false` | R5 | derived | derived from `boleto.R5` |
| `00190000090123456789701234567898610000000012345` | isValid | `false` | R5 | derived | derived from `boleto.R5` |
| `00190000090123456789701234567897510000000012345` | isValid | `false` | R6 | derived | derived from `boleto.R6` |
| `0019000009012345678970123456789761000000001234` | isValid | `false` | R1 | derived | derived from `boleto.R1` |
| `001900000901234567897012345678976100000000123450` | isValid | `false` | R1 | derived | derived from `boleto.R1` |
| `0019610000000012345000000123456789012345678` | isValid | `false` | R1 | derived | derived from `boleto.R1` |
| `001961000000001234500000012345678901234567890` | isValid | `false` | R1 | derived | derived from `boleto.R1` |
| `00196100000000123450A00001234567890123456789` | isValid | `false` | R2 | convention | `C-NORM-4` |
| `００１９６100000000123450000001234567890123456789` | isValid | `false` | R2 | convention | `C-NORM-4` |
| `   ` | isValid | `false` | R1 | convention | `C-NORM-2` |
| `  00196100000000123450000001234567890123456789	` | isValid | `true` | R2 | convention | `C-NORM-2` |
| `0019 6100 0000 0012 3450 0000 0123 4567 8901 2345 6789` | isValid | `true` | R2 | convention, masked | `C-NORM-3` |
| `90495166600000001001234567890123456789012345` | isValid | `true` | R3, R4 | derived | derived from `boleto.R3` |
| `98802000000123456781234567890123456789012345` | isValid | `true` | R4, R12 | derived | derived from `boleto.R12` |
| `23797000000000010009999999999999999999999999` | isValid | `true` | R4, R12 | derived | derived from `boleto.R12` |
| `80190123465678901234356789012343616660000012345` | isValid | `false` | R3 | derived | derived from `boleto.R3` |
| `84670000001435900240200240500024384221010811` | isValid | `true` | R3, R7, R8, R9 | secondary | `dr-a14` (seção A14, código de barras de arrecadação impresso (id 6)) |
| `84670000001-7 43590024020-9 02405000243-5 84221010811-9` | isValid | `true` | R10, R11 | secondary, masked | `dr-a14` (seção A14, linha digitável impressa (id 6)) |
| `85880000002500000642026122000000000000123456` | isValid | `true` | R8, R9 | secondary | `dr-a14` (seção A14, código de barras de arrecadação impresso (id 8)) |
| `85880000002-4 50000064202-0 61220000000-6 00000123456-0` | isValid | `true` | R10, R11 | secondary, masked | `dr-a14` (seção A14, linha digitável impressa (id 8)) |
| `84750000001435900240200240500024384221010811` | isValid | `true` | R8, R9 | derived | derived from `boleto.R9` |
| `85960000002500000642026122000000000000123456` | isValid | `true` | R8, R9 | derived | derived from `boleto.R9` |
| `85800005002500000642026122000000000000123456` | isValid | `true` | R9 | derived | derived from `boleto.R9` |
| `85800007002500000642026122000000000000123456` | isValid | `true` | R9 | derived | derived from `boleto.R9` |
| `82810000001234501234567890123456789012345605` | isValid | `true` | R9 | derived | derived from `boleto.R9` |
| `82910000001234501234567890123456789012345604` | isValid | `true` | R9 | derived | derived from `boleto.R9` |
| `86610000001234512345678123456789012345678901` | isValid | `true` | R9 | derived | derived from `boleto.R9` |
| `84680000001435900240200240500024384221010811` | isValid | `false` | R9 | derived | derived from `boleto.R9` |
| `84370000001435900240200240500024384221010811` | isValid | `false` | R8 | derived | derived from `boleto.R8` |
| `84070000001435900240200240500024384221010811` | isValid | `false` | R8 | derived | derived from `boleto.R8` |
| `74670000001435900240200240500024384221010811` | isValid | `false` | R3 | derived | derived from `boleto.R3` |
| `88888888888888888888888888888888888888888888` | isValid | `false` | R9 | derived | derived from `boleto.R9` |
| `858800000025000006420261220000000000001234569` | isValid | `false` | R1 | derived | derived from `boleto.R1` |
| `8588000000250000064202612200000000000012345` | isValid | `false` | R1 | derived | derived from `boleto.R1` |
| `85880000002-4 50000064202-0 61220000000-5 00000123456-0` | isValid | `false` | R10 | derived | derived from `boleto.R10` |
| `84670000001-7 43590024020-9 02405000243-6 84221010811-9` | isValid | `false` | R10 | derived | derived from `boleto.R10` |
| `84670000001-8 43590024020-9 02405000243-5 84221010811-9` | isValid | `false` | R10 | derived | derived from `boleto.R10` |
| `84670000001-7 43590024020-9 02405000243-5 84221010811-8` | isValid | `false` | R10 | derived | derived from `boleto.R10` |
| `85880000002-4 50000064202-0 61220000000-6 00000123456-1` | isValid | `false` | R10 | derived | derived from `boleto.R10` |
| `846700000017435900240209024050002435842210108119` | isValid | `true` | R10 | derived | derived from `boleto.R10` |
| `828300000015234501234567789012345675890123456041` | isValid | `true` | R10, R11 | derived, unconfirmed | derived from `boleto.R11` |
| `858800000024500000642020612200000006000001234560` | isValid | `true` | R10 | derived | derived from `boleto.R10` |
| `746700000017435900240209024050002435842210108119` | isValid | `false` | R3 | derived | derived from `boleto.R3` |
| `846700000017435900240209024050002435842210108118` | isValid | `false` | R10 | derived | derived from `boleto.R10` |
| `00196100000000123450000001234567890123456789` | parse | `00196100000000123450000001234567890123456789` | R1, R2, R15 | secondary | `dr-a14` (seção A14, código de barras impresso) |
| `0019 6100 0000 0012 3450 0000 0123 4567 8901 2345 6789` | parse | `00196100000000123450000001234567890123456789` | R2, R15 | convention, masked | `C-NORM-3` |
| `00190.00009 01234.567897 01234.567897 6 10000000012345` | parse | `invalid_input` | R15 | convention, masked | `DEC-47` |
| `00190000090123456789701234567897610000000012345` | parse | `invalid_input` | R15 | convention | `DEC-47` |
| `84670000001-7 43590024020-9 02405000243-5 84221010811-9` | parse | `invalid_input` | R15 | convention, masked | `DEC-47` |
| `0019610000000012345000000123456789012345678` | parse | `invalid_input` | R15 | derived | derived from `boleto.R1` |
| `00197100000000123450000001234567890123456789` | parse | `00197100000000123450000001234567890123456789` | R15 | convention | `C-SIG-2` |
| `85880000002500000642026122000000000000123456` | parse | `85880000002500000642026122000000000000123456` | R15 | convention | `C-SIG-2` |
| `0019A100000000012345000000123456789012345678` | parse | `invalid_input` | R2 | convention | `C-NORM-4` |
| `""` | parse | `invalid_input` | R1 | convention | `C-NORM-1` |
| `00196100000000123450000001234567890123456789` | getInfo | `type=bancario, bankCode=001, currency=9, dueDate=2025-02-22, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0000001234567890123456789` | R13, R16, R19 | secondary | `dr-a14` (seção A14 (fator 1000 em 22/02/2025); Carta-Circular 2.926 (campos)) |
| `00196100000000123450000001234567890123456789` | getInfo (asOf=2025-02-22) | `type=bancario, bankCode=001, currency=9, dueDate=2025-02-22, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0000001234567890123456789` | R19 | derived | derived from `boleto.R19` |
| `00190.00009 01234.567897 01234.567897 6 10000000012345` | getInfo | `type=bancario, bankCode=001, currency=9, dueDate=2025-02-22, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0000001234567890123456789` | R6, R16 | secondary, masked | `dr-a14` (seção A14, linha digitável impressa) |
| `00190000090123456789701234567897610000000012345` | getInfo (asOf=2025-02-22) | `type=bancario, bankCode=001, currency=9, dueDate=2025-02-22, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0000001234567890123456789` | R6, R19 | derived | derived from `boleto.R6` |
| `00198999900000123450123456789012345678901234` | getInfo (asOf=2025-02-21) | `type=bancario, bankCode=001, currency=9, dueDate=2025-02-21, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0123456789012345678901234` | R13, R19 | secondary | `dr-a14` (seção A14 e kmee-fator-2025: fator 9999 em 21/02/2025) |
| `00198999900000123450123456789012345678901234` | getInfo (asOf=2025-02-22) | `type=bancario, bankCode=001, currency=9, dueDate=2025-02-21, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0123456789012345678901234` | R19 | derived | derived from `boleto.R19` |
| `00193100000000123450123456789012345678901234` | getInfo (asOf=2025-02-21) | `type=bancario, bankCode=001, currency=9, dueDate=2025-02-22, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0123456789012345678901234` | R13, R19 | secondary | `dr-a14` (seção A14 e kmee-fator-2025: fator 1000 em 22/02/2025) |
| `00193100000000123450123456789012345678901234` | getInfo (asOf=2000-07-03) | `type=bancario, bankCode=001, currency=9, dueDate=2000-07-03, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0123456789012345678901234` | R19 | derived | derived from `boleto.R19` |
| `00195166600000123450123456789012345678901234` | getInfo (asOf=2026-12-20) | `type=bancario, bankCode=001, currency=9, dueDate=2026-12-20, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0123456789012345678901234` | R13, R19 | secondary | `dr-a14` (seção A14: 20/12/2026 dá o fator 1666) |
| `00195166600000123450123456789012345678901234` | getInfo | `type=bancario, bankCode=001, currency=9, dueDate=2026-12-20, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0123456789012345678901234` | R19 | derived | derived from `boleto.R19` |
| `00194169700000123450123456789012345678901234` | getInfo (asOf=2027-01-20) | `type=bancario, bankCode=001, currency=9, dueDate=2027-01-20, amount=123.45, segment=null, valueType=null, reference=null, companyId=null, freeField=0123456789012345678901234` | R13, R19 | secondary | `dr-a14` (seção A14: 20/01/2027 dá o fator 1697) |
| `23797000000000010009999999999999999999999999` | getInfo (asOf=2026-12-20) | `type=bancario, bankCode=237, currency=9, dueDate=null, amount=10.00, segment=null, valueType=null, reference=null, companyId=null, freeField=9999999999999999999999999` | R18 | derived | derived from `boleto.R18` |
| `00194166600000000000123456789012345678901234` | getInfo (asOf=2026-12-20) | `type=bancario, bankCode=001, currency=9, dueDate=2026-12-20, amount=0.00, segment=null, valueType=null, reference=null, companyId=null, freeField=0123456789012345678901234` | R16 | derived | derived from `boleto.R16` |
| `00199050000000123450123456789012345678901234` | getInfo | `invalid_input` | R20 | derived | derived from `boleto.R20` |
| `00197100000000123450000001234567890123456789` | getInfo | `invalid_check_digit` | R14 | derived | derived from `boleto.R14` |
| `0019610000000012345000000123456789012345678` | getInfo | `invalid_input` | R14 | derived | derived from `boleto.R14` |
| `00196100000000123450000001234567890123456789` | getInfo (asOf=2026-02-30) | `invalid_argument` | R23 | convention | `C-OPT-2` |
| `00195166600000123450123456789012345678901234` | getInfo (asOf=9999-12-31) | `invalid_argument` | R19, R23 | convention | `boleto.R19` |
| `00197600000000123450123456789012345678901234` | getInfo (asOf=0001-01-01) | `invalid_argument` | R19, R23 | convention | `boleto.R19` |
| `""` | getInfo (asOf=2026-02-30) | `invalid_argument` | R23 | convention | `C-SIG-12` |
| `00196100000000123450000001234567890123456789` | getInfo (foo=True) | `invalid_argument` | R23 | convention, unknown-option | `C-OPT-1` |
| `98802000000123456781234567890123456789012345` | getInfo | `unsupported` | R17 | derived | derived from `boleto.R17` |
| `98803000000123456781234567890123456789012345` | getInfo | `invalid_check_digit` | R14 | derived | derived from `boleto.R14` |
| `84670000001435900240200240500024384221010811` | getInfo | `type=arrecadacao, bankCode=null, currency=null, dueDate=null, amount=143.59, segment=4, valueType=6, reference=null, companyId=0024, freeField=0200240500024384221010811` | R21, R22 | secondary, unconfirmed | `dr-a14` (seção A14, código de barras impresso (id 6, segmento 4)) |
| `84670000001-7 43590024020-9 02405000243-5 84221010811-9` | getInfo | `type=arrecadacao, bankCode=null, currency=null, dueDate=null, amount=143.59, segment=4, valueType=6, reference=null, companyId=0024, freeField=0200240500024384221010811` | R10, R21, R22 | secondary, unconfirmed, masked | `dr-a14` (seção A14, linha digitável impressa (id 6)) |
| `85880000002500000642026122000000000000123456` | getInfo | `type=arrecadacao, bankCode=null, currency=null, dueDate=null, amount=250.00, segment=5, valueType=8, reference=null, companyId=0064, freeField=2026122000000000000123456` | R21, R22 | secondary, unconfirmed | `dr-a14` (seção A14, código de barras impresso (id 8, segmento 5)) |
| `85880000002-4 50000064202-0 61220000000-6 00000123456-0` | getInfo | `type=arrecadacao, bankCode=null, currency=null, dueDate=null, amount=250.00, segment=5, valueType=8, reference=null, companyId=0064, freeField=2026122000000000000123456` | R10, R21, R22 | secondary, unconfirmed, masked | `dr-a14` (seção A14, linha digitável impressa (id 8)) |
| `84750000001435900240200240500024384221010811` | getInfo | `type=arrecadacao, bankCode=null, currency=null, dueDate=null, amount=null, segment=4, valueType=7, reference=00000014359, companyId=0024, freeField=0200240500024384221010811` | R21 | derived | derived from `boleto.R21` |
| `85960000002500000642026122000000000000123456` | getInfo | `type=arrecadacao, bankCode=null, currency=null, dueDate=null, amount=null, segment=5, valueType=9, reference=00000025000, companyId=0064, freeField=2026122000000000000123456` | R21 | derived | derived from `boleto.R21` |
| `86610000001234512345678123456789012345678901` | getInfo | `type=arrecadacao, bankCode=null, currency=null, dueDate=null, amount=123.45, segment=6, valueType=6, reference=null, companyId=12345678, freeField=123456789012345678901` | R21, R22 | derived, unconfirmed | derived from `boleto.R21` |
| `86620000000000012345678123456789012345678901` | getInfo | `type=arrecadacao, bankCode=null, currency=null, dueDate=null, amount=0.00, segment=6, valueType=6, reference=null, companyId=12345678, freeField=123456789012345678901` | R22 | derived, unconfirmed | derived from `boleto.R22` |
| `84680000001435900240200240500024384221010811` | getInfo | `invalid_check_digit` | R14 | derived | derived from `boleto.R9` |
| `85880000002-4 50000064202-0 61220000000-5 00000123456-0` | getInfo | `invalid_check_digit` | R14 | derived | derived from `boleto.R10` |
| `858800000025000006420261220000000000001234569` | getInfo | `invalid_input` | R14 | derived | derived from `boleto.R1` |
| `00196100000000123450000001234567890123456789` | format | `00190.00009 01234.567897 01234.567897 6 10000000012345` | R24, R25 | secondary | `dr-a14` (printed LD of the same example); fields recomputed and matched |
| `84670000001435900240200240500024384221010811` | format | `84670000001-7 43590024020-9 02405000243-5 84221010811-9` | R24, R25 | secondary | `dr-a14` (printed arrecadação LD); DVs recomputed and matched (R10, R11) |
| `00190000090123456789701234567897610000000012345` (47-digit LD) | format | error `invalid_input` | R24 | derived | a 44-digit barcode is needed. A LD is refused, as in R15 |

Round trip (C-SIG-3): holds for the forms where `parse` succeeds (the 44-digit barcode). For the LD, see open point 1.

## Open points

1. **LD in `parse` and `getInfo` (DEC-47).** `parse` takes only the barcode; an LD gives `invalid_input`. `getInfo` accepts an LD, as `isValid` does (C-SIG-6). Recommendation: keep DEC-47 for now, with `parse` for the barcode only. If the LD must also go through `parse`, the rule is simple: `parse` checks the LD DVs (as `isValid` does) before it builds the barcode. Then a wrong DV never becomes a valid barcode, and the reason for DEC-47 no longer holds. Pending decision DEC-85.
2. **Canonical form.** The 44-digit barcode (DEC-47). No change.
3. **Identifiers 0 to 5 and first digit 8.** The arrecadação layout (read) defines only 6 to 9 for the identifier; 0 to 5 stay a convention (`false`). The first digit 8 is "constante 8 para identificar arrecadação" (page 6). Six STR codes start with 8 (803, 804, 805, 807, 808 and 810, in `bcb-participantes-str`), but none takes part in the clearing (column "Participa_da_Compe" = Não). Recommendation: keep R3. The STR does not say whether any of them issues a boleto.
4. **Decimal places and blocks (R11, R22).** The arrecadação layout says "em reais" and 11 positions, but does not say how many decimal places the value has. We use 2 places (unconfirmed). The LD blocks use the weights and the map of the general DV: the layout does not say so, but the eight printed LD blocks (`dr-a14`) match, and no printed example has remainder 10 in a block (unconfirmed).
5. **Arrecadação layout.** Resolved: the text we read is layout version 08 (in force 01/06/2026), the same file as in `sources.json`.
6. **Bancário text.** Resolved for the fields and the DVs (FB-0061, annex V). Still open: the factor formula. Field 5 sends it to "anexo VI", which in the text we read covers returns. See point 9.
7. **Date of Carta-Circular 2.926/2000.** The text we read says 24/07/2000, and so does the PDF body: `pdftotext` on `spec/evidence/bcb-cc-2926-2000.pdf` reads "Brasília, 24 de julho de 2000" (checked 2026-12-24). Note 90 of the compilation and the PDF Title metadata say 25/07/2000. Resolved by the letter's own date, not by the metadata.
8. **Printed examples of the layout.** The worked examples of the layout (items 08 and 10, pages 14 to 17) use identifier 2, which the layout itself does not define (6 to 9). They prove the arithmetic (sums 139 and 705), but they cannot be `isValid` vectors. The printed LD and barcode vectors come from `dr-a14` (note 17 is `unknown_url`).
9. **Factor and date (R19, R23).** Pending decision DEC-85. Recommendation: (a) with `asOf`, the date with this factor nearest to `asOf`, within 4500 days on either side; this covers any issue and due date less than 12 years apart. (b) Without `asOf`, the cycle that starts on 22/02/2025 (the last restart cited), to 22/02/2025 + 9000 days. Alternative: require `asOf` (without it, `invalid_argument`). C-SIG-11 is not the rule: the factor is not a table row, and "every date in force" does not give one date. The default at 22/02/2025 stops being valid when that cycle ends (around 2049).
10. **Source for the restart (22/02/2025).** Only `dr-a14` and the Kmee blog (both Tier 2) give the date. We need a second source (Carta, Circular or FEBRABAN) for the restart.
11. **Situação 2 (R17).** In `isValid`, settled: the Situação 2 DVs are the same (FB-0061, fields 1 to 4). In `getInfo`, pending decision DEC-85. Recommendation: `unsupported` until the ISPB output is decided. Alternative: return the ISPB in its own field.
12. **Segments 0 and 8 (R12).** The layout defines segments 1 to 7 and 9. `isValid` accepts 0 and 8 today, because R12 does not check the segment. Pending decision DEC-85. Options: (a) keep R12; (b) reject 0 and 8. Recommendation: (b), because the layout we read does not define those segments.
13. **Is the Carta-Circular still in force?** Res. 443 revokes Circular 3.598 (and 3.656 and 3.956) and does not cite Carta 2.926. We did not check whether the Carta is still in force. R4, R6, R16 and R18 rest on it.
14. **Factor between 0001 and 0999 (R20).** Convention: `getInfo` gives `invalid_input`; `isValid` accepts (R12). Recommendation: keep.
15. **Zero amount.** A zero amount is `"0.00"`, not `null`. The Carta-Circular (page 3) says zeros when the barcode has no value. Recommendation: keep.
