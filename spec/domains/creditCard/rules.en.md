# Credit Card Number (`creditCard`)

> Catalog (generated, do not edit): family `payments` · `creditCard.isValid` (consensus, unconfirmed, no contract yet)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

The card number (PAN, Primary Account Number) identifies the account of a payment card. It has 12 to 19 digits. The last digit is a check digit, computed with the Luhn algorithm (modulus 10). The format is from ISO/IEC 7812-1, which is paid and was not read. No Brazilian law covers the arithmetic of these numbers. So the rules in this document are consensus, from a secondary source.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `dr-a17` | Secondary research compilation (Dec 2026), section A17 (credit cards) | 2 | Section A17: 12 to 19 digits; last digit by Luhn (modulus 10); ISO/IEC 7812-1 cited; offline detection is for UX only | read | Cites ISO/IEC 7812-1 but does not reproduce its text. Checked for internal consistency, not as an authority |
| `iso-iec-7812-1` | ISO/IEC 7812-1:2017 (paid standard) | 2 | Not read | unconfirmed | File missing. Source cited by `dr-a17`, not read |

What the sources do **not** settle: the exact Luhn steps (doubling every second digit, subtracting 9 above 9). Section A17 names the algorithm but does not describe the steps. The steps in R4 are our reading of the method. Brand prefixes (BIN or IIN) come from acquirer tables, and none of them was read as an official source (DEC-117).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `creditCard.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-7 and C-NORM-8 apply. C-NORM-5 does not (digits only).
- Separators (C-NORM-3): only the ASCII space (`creditCard.R2`). Hyphen, dot and slash are invalid characters.
- Alphabet: ASCII digits `0`-`9`.
- Length: 12 to 19 digits after normalisation (`creditCard.R1`). No padding (C-NORM-7).
- Canonical form: the digits, without spaces. Example: `4111111111111111`.

## Rules

| Id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `creditCard.R1` | After normalisation the value has 12 to 19 ASCII digits | isValid | `dr-a17` (A17: "PANs de 12 a 19 dígitos"); `iso-iec-7812-1` (cited by `dr-a17`) | consensus | cited |
| `creditCard.R2` | Only the ASCII space is a separator. Any other character makes the value invalid | isValid | C-NORM-3 | convention | n/a |
| `creditCard.R3` | The last digit is the check digit. The value passes when the Luhn sum S (R4) is divisible by 10 (S mod 10 = 0) | isValid | `dr-a17` (A17: "last digit by the Luhn algorithm (modulus 10)"); `iso-iec-7812-1` (cited) | consensus | cited |
| `creditCard.R4` | Luhn steps. Starting from the rightmost digit, double the second, fourth, sixth digit and so on, always counting from the right. If a doubled value is above 9, subtract 9. S = sum of all the digits after that step | isValid | No source we read describes the steps. Our reading of the Luhn method | consensus | unconfirmed |
| `creditCard.R5` | An all-zero value of valid length passes (S = 0). No rule rejects it | isValid | This document's convention (no source) | convention | n/a |
| `creditCard.R6` | No check of brand, BIN, IIN or issuer (DEC-117). A number that passes Luhn may not exist | isValid | DEC-117; `dr-a17` (offline detection is for user experience only) | convention | n/a |
| `creditCard.R7` | `isValid` returns `true` when R1 to R4 hold, and `false` otherwise. A bad value never raises an error (C-SIG-1) | isValid | C-SIG-1 | convention | n/a |

Worked example (`4111111111111111`, 16 digits):

- Doubled digits: the seven `1` in positions 2, 4, ..., 14 counted from the right (position 1 is the last digit; each `1` becomes 2), and the `4` in position 16 (it becomes 8).
- Digits not doubled: the eight remaining `1`.
- S = 7 × 2 + 8 + 8 × 1 = 30. S mod 10 = 0, so R3 holds.

## Edge cases

- `""` and `"   "`: `isValid` false (R1). Convention.
- `"4111 1111 1111 1111"`: valid. The space is a separator (R2).
- `"4111-1111-1111-1111"` and `"4111.1111.1111.1111"`: invalid (R2). No source gives card separators, so refusing them is a convention.
- `"411111111111"` (12 digits): the length is right, but S is not divisible by 10. `isValid` false (R3). `"411111111117"` (the same value with the correct check digit) is valid.
- `"41111111111"` (11 digits): invalid (R1).
- `"0000000000000000"`: valid (R5). The sum is 0, and no rule rejects it.
- `"４１１１１１１１１１１１１１１１"` (full-width digits): invalid (C-NORM-4).
- A value of more than 256 characters: `isValid` false without more work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `4111111111111111` | isValid | true | R1-R5, R7 | derived | sum 30 (R4) |
| `4111111111111112` | isValid | false | R3 | derived | sum 31 |
| `4012888888881881` | isValid | true | R1-R4 | derived | sum 90 |
| `5555555555554444` | isValid | true | R1-R4 | derived | sum 60 |
| `378282246310005` | isValid | true | R1-R4 | derived | 15 digits, sum 60 |
| `411111111117` | isValid | true | R1, R3 | derived | 12 digits, sum 30 |
| `411111111111` | isValid | false | R3 | derived | 12 digits, sum 24 |
| `41111111111` | isValid | false | R1 | derived | 11 digits |
| `4111-1111-1111-1111` | isValid | false | R2 | derived | hyphen |
| `0000000000000000` | isValid | true | R5 | derived | sum 0 |

The brands' test numbers (for example `4111111111111111`) pass Luhn. `isValid` does not tell them apart from real numbers (R6). Use them as test data, not as proof that a card exists.

## Open points

1. **Luhn steps (R4) not read.** ISO/IEC 7812-1 is paid and was not read. Next step: read the standard, or find a free text that describes the method.
2. **Brand and BIN** (DEC-117). Offline detection serves the interface, not routing. That decision belongs to the acquirer's table.
3. **Length 12 to 19.** It comes from `dr-a17`. If ISO/IEC 7812-1 allows another length, R1 changes as a minor version (C-VER-2).
4. **Separators.** Only the space is accepted. No source we read defines card separators, so refusing a hyphen is a convention.
