# Global Trade Item Number (`gtin`)

> Catalog (generated, do not edit): family `products` · `gtin.getInfo` (consensus, read, no contract yet), `gtin.isValid` (consensus, read, no contract yet)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

The GTIN identifies a trade product worldwide. It appears in the EAN and UPC barcodes. It has 8, 12, 13 or 14 digits, and the last one is the check digit. GS1 defines the format. GS1 is a standards body, not a government body. So the rules in this document have `consensus` provenance, which is the ceiling for Tier 2 sources.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `gs1-gtin` | GS1, "How to calculate a check digit manually" (GS1 services page; text read from the rendered page) | 2 | ID Key format table (GTIN-8, 12, 13, 14); steps 1 to 3; GTIN-13 example | read | It is the calculator page, not the general specification. It gives the example `6291041500213` with sum 57 and check digit 3 |

What the source does **not** settle: the internal structure of the GTIN (company prefix, item reference, GTIN-14 indicator digit). The page does not define those fields, and this document does not use them.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `gtin.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `gtin.getInfo` | inspect | `(value: string) -> Record` | none | `invalid_input`, `invalid_check_digit` |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-7 and C-NORM-8 apply. C-NORM-5 does not (digits only).
- Separators (C-NORM-3): only the ASCII space, at any position. Hyphen, dot and slash are invalid characters.
- Alphabet: ASCII digits `0`-`9`.
- Accepted lengths: 8, 12, 13 and 14 (`gtin.R1`). No padding (C-NORM-7).
- Canonical form: the digits, without separators. Example: `6291041500213`.

## Rules

| Id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `gtin.R1` | After normalisation the value has 8, 12, 13 or 14 ASCII digits. Other lengths are invalid, including 9, 10 and 11 | all | `gs1-gtin` (ID Key format table) | consensus | read |
| `gtin.R2` | Weights run from the right, not counting the check digit. The digit next to the check digit has weight 3. The next one has weight 1, and so on, alternating | getInfo, isValid | `gs1-gtin` (step 1, "x3 x1") | consensus | read |
| `gtin.R3` | S = sum of the data digits times their weights (R2). Check digit = (10 − S mod 10) mod 10. If S mod 10 is 0, the check digit is 0, not 10 | getInfo, isValid | `gs1-gtin` (steps 2 and 3) | consensus | read |
| `gtin.R4` | `isValid` returns `true` when R1 holds and the last digit equals the digit from R3. Otherwise it returns `false` | isValid | R1 to R3 | convention | n/a |
| `gtin.R5` | `getInfo` returns a record with `type` ("GTIN-8", "GTIN-12", "GTIN-13" or "GTIN-14"), `value` (canonical form) and `checkDigit`. If the length is wrong (R1) it raises `invalid_input`. If the length is right and the digit does not match (R3) it raises `invalid_check_digit` | getInfo | R1, R3; C-ERR-1 | convention | n/a |
| `gtin.R6` | Only the length and the check digit are checked. The GS1 prefix and the item reference are not read | all | `gs1-gtin` (what the source does not define) | convention | n/a |

Weights by length (from the right, R2). The weights always start with 3 next to the check digit:

| Length | Data digits (without the check digit) | Weights, left to right |
|---|---|---|
| GTIN-8 | 7 | 3, 1, 3, 1, 3, 1, 3 |
| GTIN-12 | 11 | 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3 |
| GTIN-13 | 12 | 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3 |
| GTIN-14 | 13 | 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3 |

Worked example (GTIN-13 `6291041500213`, GS1's own example):

- Data: `629104150021`. Weights (R2): 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3.
- Products: 6×1 = 6; 2×3 = 6; 9×1 = 9; 1×3 = 3; 0×1 = 0; 4×3 = 12; 1×1 = 1; 5×3 = 15; 0×1 = 0; 0×3 = 0; 2×1 = 2; 1×3 = 3.
- S = 57. S mod 10 = 7. Check digit = 10 − 7 = 3 (R3). The last digit of the value is 3, so R4 holds.

Worked example (GTIN-8 `73513537`):

- Data: `7351353`. Weights: 3, 1, 3, 1, 3, 1, 3.
- Products: 21, 3, 15, 1, 9, 5, 9. S = 63. Check digit = 10 − 3 = 7.

Zero case (GTIN-8 `50000050`):

- Data: `5000005`. Weights: 3, 1, 3, 1, 3, 1, 3. Products: 15, 0, 0, 0, 0, 0, 15. S = 30. S mod 10 = 0, so the check digit is 0, not 10.

## Edge cases

- `""` and `"   "`: `isValid` false; `getInfo` raises `invalid_input` (R1). Convention.
- `"1234567"` (7 digits) and `"36000291452"` (11 digits): invalid (R1). There is no GTIN of 7, 9, 10 or 11 digits.
- `"036000291452"`: valid. The leading zero is significant (C-NORM-1); this is a 12-digit GTIN-12.
- `"04006381333931"` (GTIN-14 with a leading zero) and `"4006381333931"` (GTIN-13): both valid. A leading zero does not change the check digit, because the GTIN-14 weights start with 3 on the right (R2).
- `"4 006 381 333 931"`: valid. The space is a separator (C-NORM-3; R1 holds after cleaning).
- `"4006-381-333931"`: invalid. A hyphen is not a GTIN separator (C-NORM-3).
- `"４００６３８１３３３９３１"` (full-width digits): invalid (C-NORM-4).
- `"00000000"`: valid, because the sum is 0 and the check digit is 0 (R3). No rule rejects an all-zero GTIN. Convention.
- `"6291041500214"`: wrong check digit (it should be 3). `isValid` false (R4). `getInfo` raises `invalid_check_digit` (R5).
- A value of more than 256 characters: `isValid` false without more work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `73513537` | isValid | true | R1-R4 | derived | computed from R2, R3 |
| `036000291452` | isValid | true | R1-R4 | derived | computed from R2, R3 |
| `6291041500213` | isValid | true | R1-R4 | secondary | `gs1-gtin` (example, sum 57, check 3) |
| `4006381333931` | isValid | true | R1-R4 | derived | computed from R2, R3 |
| `10614141000415` | isValid | true | R1-R4 | derived | GTIN-14, computed from R2, R3 |
| `50000050` | isValid | true | R3 | derived | sum 30, check 0 |
| `6291041500214` | isValid | false | R3, R4 | derived | check digit should be 3 |
| `73513538` | isValid | false | R3, R4 | derived | check digit should be 7 |
| `6291041500213` | getInfo | `{type: "GTIN-13", value: "6291041500213", checkDigit: "3"}` | R5 | secondary | `gs1-gtin` (example) |
| `6291041500214` | getInfo | `invalid_check_digit` | R5 | derived | check digit should be 3 |
| `1234567` | isValid | false | R1 | convention | C-NORM-7 |

Property (C-SIG-3): for every `x` where `getInfo(x)` succeeds, `getInfo(x).value` is the canonical form of `x`.

## Open points

1. **GS1 specification not read.** The weight rule comes from the calculator page (Tier 2). Next step: read the GS1 General Specifications and confirm the weights for GTIN-8, 12 and 14.
2. **GTIN-14 indicator digit** is not checked. No source we read defines its use.
3. **GS1 company prefix** is not checked. The prefix range table is a GS1 table that is not archived.
4. **Provenance ceiling is `consensus`.** GS1 is not a government body, so no rule in this domain can be `official` (C-PROV-1).
