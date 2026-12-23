# Credit Card Number (`creditCard`)

> Catalog (generated, do not edit): family `payments` · `creditCard.isValid` (consensus, read)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

The card number (PAN, Primary Account Number) identifies the account of a payment card. It has 12 to 19 digits. The last digit is a check digit, computed with the Luhn algorithm (modulus 10). No Brazilian law governs the arithmetic of these numbers. So the rules are consensus rules, with a public secondary source.

## Sources

| Id | Source | Tier | Location | Status | Notes |
|---|---|---|---|---|---|
| `dr-a17` | Secondary research compilation (Dec 2026), section A17 (credit cards) | 2 | Section A17: 12 to 19 digits; last digit by Luhn (modulus 10) | read | Cites ISO/IEC 7812-1 but does not reproduce its text |
| `luhn-wikipedia` | Wikipedia, "Luhn algorithm" (en), description of the method | 3 | Steps: double every second digit counting from the right; subtract 9 above 9; sum divisible by 10 | read | Public description. Not ISO/IEC 7812-1 |
| `stripe-testing-cards` | Stripe, "Testing" (test card numbers published by the provider) | 2 | Table of test numbers by brand | read | Test-mode numbers, not real cards. Used only as vectors |
| `iso-iec-7812-1` | ISO/IEC 7812-1:2017 (paid standard) | 2 | Not read | unconfirmed | Not read. File missing. Cited by `dr-a17` |

What the sources **do not** settle: ISO/IEC 7812-1 has not been read, so any rule that rests only on it stays unconfirmed. The Luhn steps (R4) come from the public Wikipedia description. Brand prefixes (BIN or IIN) come from acquirer tables, and none of them has been read as an official source (DEC-117).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `creditCard.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-7 and C-NORM-8 apply. C-NORM-5 does not apply (digits only).
- Separators (C-NORM-3): only the ASCII space (`creditCard.R2`). Hyphen, dot and slash are invalid characters.
- Alphabet: ASCII digits `0`-`9`.
- Length: 12 to 19 digits after normalisation (`creditCard.R1`). No padding (C-NORM-7).
- Canonical form: the digits, without spaces. Example: `4242424242424242`.

## Rules

| Id | Statement | Applies to | Source (id + location) | Provenance | Status |
|---|---|---|---|---|---|
| `creditCard.R1` | After normalisation, the value has 12 to 19 ASCII digits | isValid | `dr-a17` (A17: "PANs of 12 to 19 digits"); `iso-iec-7812-1` (not read) | consensus | read (dr-a17); ISO not read |
| `creditCard.R2` | Only the ASCII space is a separator. Any other character makes the value invalid | isValid | C-NORM-3 | convention | n/a |
| `creditCard.R3` | The last digit is the check digit. The value passes when the Luhn sum S (R4) is divisible by 10 (S mod 10 = 0) | isValid | `dr-a17` (A17: "last digit by the Luhn algorithm (modulus 10)"); `luhn-wikipedia`; `iso-iec-7812-1` (not read) | consensus | read; ISO not read |
| `creditCard.R4` | Luhn steps. Starting from the rightmost digit, double every second digit, counting from the right (the second, fourth, sixth and so on). If a doubled digit is greater than 9, subtract 9. S = sum of all digits after this step | isValid | `luhn-wikipedia` ("Description" section); vectors from `stripe-testing-cards` | consensus | read |
| `creditCard.R5` | A value of only zeros, with a valid length, passes (S = 0). No rule rejects it | isValid | Convention of this document (no source) | convention | n/a |
| `creditCard.R6` | No check of brand, BIN, IIN or issuer (DEC-117). A number that passes Luhn may not exist | isValid | DEC-117; `dr-a17` (offline detection serves only the user experience) | convention | n/a |
| `creditCard.R7` | `isValid` returns `true` when R1 to R4 hold, and `false` otherwise. A bad value never raises an error (C-SIG-1) | isValid | C-SIG-1 | convention | n/a |

Worked example (`4242424242424242`, 16 digits). Counting from the right, position 1 is the last digit. The even positions are doubled. Every digit is `4` or `2`. Doubled `4` gives `8` (no subtraction), and doubled `2` gives `4`:

- Even positions (doubled): each `4` becomes `8`, 8 times = 64. Odd positions: each `2` stays `2`, 8 times = 16. Sum S = 80.
- S mod 10 = 0, so R3 holds.

## Edge cases

- `""` and `"   "`: `isValid` false (R1). Convention.
- `"4242 4242 4242 4242"`: valid. The space is a separator (R2).
- `"4242-4242-4242-4242"`: invalid (R2). No source read defines card separators, so refusing a hyphen is a convention.
- `"4242424242424243"`: invalid (R3). Wrong last digit.
- `"424242424242"` (12 digits) and `"4242424242424242428"` (19 digits): valid (R1, R3). Test numbers derived from the Luhn rule, not issued cards.
- `"42424242424"` (11 digits) and `"42424242424242424242"` (20 digits): invalid (R1).
- `"0000000000000000"`: valid (R5). Sum 0, and no rule rejects it.
- Value with a letter (`"4242a42424242424"`): `false` (R2, R7). Does not raise an error.
- Full-width digits (`４２４２...`): invalid (C-NORM-4).
- Value longer than 256 characters: `isValid` false without further work (C-NORM-8).

## Examples

The valid-number vectors are test numbers published by Stripe (`stripe-testing-cards`). The invalid and boundary-length cases are derived from the rules.

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `4242424242424242` | isValid | true | R1, R3, R4 | secondary | Stripe, Visa |
| `5555555555554444` | isValid | true | R1, R3, R4 | secondary | Stripe, Mastercard |
| `378282246310005` | isValid | true | R1, R3, R4 | secondary | Stripe, American Express (15 digits) |
| `6011111111111117` | isValid | true | R1, R3, R4 | secondary | Stripe, Discover |
| `3566002020360505` | isValid | true | R1, R3, R4 | secondary | Stripe, JCB |
| `4000056655665556` | isValid | true | R1, R3, R4 | secondary | Stripe, Visa debit |
| `4000000000000002` | isValid | true | R3, R6 | secondary | Stripe, number the provider declines; passes Luhn (R6) |
| `4242 4242 4242 4242` | isValid | true | R2 | convention | C-NORM-3 |
| `4242-4242-4242-4242` | isValid | false | R2 | convention | C-NORM-3 |
| `4242424242424243` | isValid | false | R3 | derived | last digit changed |
| `424242424242` | isValid | true | R1, R3 | derived | 12 digits, S mod 10 = 0 |
| `42424242424` | isValid | false | R1 | derived | 11 digits |
| `4242424242424242428` | isValid | true | R1, R3 | derived | 19 digits |
| `42424242424242424242` | isValid | false | R1 | derived | 20 digits |
| `0000000000000000` | isValid | true | R5 | convention | sum 0 |
| `""` | isValid | false | R1 | convention | empty |
| `4242a42424242424` | isValid | false | R2, R7 | convention | letter |

## Open points

1. **ISO/IEC 7812-1 not read.** The standard is paid. Until it is read, R1 and R3 rest on `dr-a17` and on the public Luhn description. The length rule (12 to 19) has not been checked against the standard.
2. **Brand and BIN** (DEC-117). Offline detection serves the interface, not routing decisions. That decision belongs to the acquirer's table.
3. **Length 12 to 19.** Comes from `dr-a17`. If ISO/IEC 7812-1 accepts another length, R1 changes as a minor version (C-VER-2).
4. **Separators.** Only the space is accepted. No source read defines card separators, so refusing a hyphen is a convention.
