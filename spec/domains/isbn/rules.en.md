# International Standard Book Number (`isbn`)

> Catalog (generated, do not edit): family `products` · `isbn.format` (consensus, read, no contract yet), `isbn.getInfo` (consensus, read, no contract yet), `isbn.isValid` (consensus, read, no contract yet), `isbn.parse` (consensus, read, no contract yet)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

The ISBN identifies a book, or one edition or format of a book, from one publisher. The International ISBN Agency defines the standard, and the national agencies assign the numbers. Since 1 January 2007, agencies issue only 13-digit ISBNs. The number has five elements: the GS1 prefix (978 or 979), the registration group, the publisher, the title and the check digit. Hyphens and spaces are for reading only.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `isbn-international` | ISBN International Users' Manual, 7th edition (English docx), archived as `isbn-international-users-manual-7ed.docx` | 2 | §5 (intro: 13 digits since 2007; hyphens and spaces have no meaning); §5.1 (prefixes 978 and 979); §5.5 (check digit); Appendix A1.1 (steps 1 to 3) | read | Agency manual, not law. The manual's landing page is archived too (part 1), but it does not carry the rule |

What the source does **not** settle: the split into registration group, publisher, title and edition depends on range tables (RangeMessage) that are not archived. The manual does not print those tables. It also gives no ISBN-10 rule we can check: it says agencies issue only 13 digits.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `isbn.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `isbn.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `isbn.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `isbn.getInfo` | inspect | `(value: string) -> Record` | none | `invalid_input`, `invalid_check_digit` |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-7 and C-NORM-8 apply. C-NORM-5 does not (digits only).
- Separators (C-NORM-3): hyphen `-` and the ASCII space, at any position and any number of times. Other characters are invalid.
- Alphabet: ASCII digits `0`-`9`. The `X` of ISBN-10 does not exist in ISBN-13 and is invalid.
- Length: exactly 13 after normalisation (`isbn.R1`, DEC-115). No padding (C-NORM-7).
- Canonical form: 13 digits, without hyphens or spaces. Example: `9789295055124` (DEC-116).

## Rules

| Id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `isbn.R1` | After normalisation the value has 13 ASCII digits. A 10-digit value (ISBN-10) is invalid, by DEC-115 | all | `isbn-international` (§5, intro: 13 digits only since 1 January 2007) | consensus | read |
| `isbn.R2` | The hyphen and the ASCII space are separators, at any position. They carry no meaning in the number. Any other character makes the value invalid | all | C-NORM-3; `isbn-international` (§5, intro: "no lexical significance") | convention | n/a |
| `isbn.R3` | The first three digits are 978 or 979, the GS1 prefixes made available to the ISBN system | all | `isbn-international` (§5.1) | consensus | read |
| `isbn.R4` | Check digit. The first 12 digits are multiplied alternately by 1 and 3, from left to right. S = sum of the products. Check digit = (10 − S mod 10) mod 10. If S mod 10 is 0, the check digit is 0 | getInfo, isValid | `isbn-international` (§5.5; Appendix A1.1, steps 1 to 3 and formula) | consensus | read |
| `isbn.R5` | `isValid` returns `true` when R1 to R4 hold. Otherwise it returns `false` | isValid | R1 to R4 | convention | n/a |
| `isbn.R6` | `format` returns the 13 digits without separators when R1 and R2 hold. It does not check R3 or R4 (C-SIG-2). There is no hyphenated display (DEC-116) | format | C-SIG-2; DEC-116 | convention | n/a |
| `isbn.R7` | `parse` returns the canonical form when R1 and R2 hold. It does not check R3 or R4 (C-SIG-2) | parse | C-NORM-6; C-SIG-2 | convention | n/a |
| `isbn.R8` | `getInfo` returns `{canonical, prefix, checkDigit}`: `prefix` is "978" or "979", `checkDigit` is one digit as text. If R1, R2 or R3 fails, it raises `invalid_input`. If R1 to R3 hold and R4 fails, it raises `invalid_check_digit` | getInfo | R1 to R4; C-ERR-1 | convention | n/a |

Worked example (ISBN `978-92-95055-12-4`, the manual's own example):

- First 12 digits: 9 7 8 9 2 9 5 0 5 5 1 2. Weights: 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3 (R4).
- Products: 9, 21, 8, 27, 2, 27, 5, 0, 5, 15, 1, 6. S = 126.
- S mod 10 = 6. Check digit = 10 − 6 = 4. The last digit of the number is 4, so R4 holds.

## Edge cases

- `""` and `"   "`: `isValid` false; `format`, `parse` and `getInfo` raise `invalid_input` (R1). Convention.
- `"030640615X"` (ISBN-10 with X): invalid (R1, DEC-115). `"0306406152"` (a valid ISBN-10): also invalid, for the same reason.
- `"978030640615"` (12 digits) and `"97803064061577"` (14 digits): invalid (R1). No padding.
- `"978-0-306-40615-7"`: valid. The hyphen can sit anywhere (R2).
- `"978 0306406157"` and `"9780306406157 "` (trailing space): valid. The space is a separator, and the outer spaces go in the trim step (C-NORM-2).
- `"977-0306406157"` (prefix 977): invalid (R3). The prefix is neither 978 nor 979.
- `"9780306406158"`: wrong check digit (it should be 7). `isValid` false (R4). `getInfo` raises `invalid_check_digit` (R8).
- `"９７８０３０６４０６１５７"` (full-width digits): invalid (C-NORM-4).
- A value of more than 256 characters: `isValid` false without more work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `978-92-95055-12-4` | isValid | true | R1-R5 | secondary | `isbn-international` (§5, example) |
| `978 92 95055 12 4` | parse | `9789295055124` | R2, R7 | secondary | `isbn-international` (§5, example with spaces) |
| `978-92-95055-12-4` | format | `9789295055124` | R2, R6 | secondary | `isbn-international` (§5, example) |
| `9780306406157` | isValid | true | R1-R5 | derived | computed from R4 |
| `9780306406158` | isValid | false | R4, R5 | derived | check digit should be 7 |
| `9791032305690` | isValid | true | R3, R4 | derived | prefix 979, sum 110, check 0 |
| `9770306406157` | isValid | false | R3 | derived | prefix 977 |
| `0306406152` | isValid | false | R1 | derived | ISBN-10 |
| `9780306406158` | getInfo | `invalid_check_digit` | R8 | derived | check digit should be 7 |
| `9780306406157` | getInfo | `{canonical: "9780306406157", prefix: "978", checkDigit: "7"}` | R8 | derived | computed from R4 |

Property (C-SIG-3): for every `x` where `parse(x)` succeeds, `parse(format(x)) == parse(x)` and `isValid(format(x)) == isValid(x)`.

## Open points

1. **ISBN-10 is out of scope** (DEC-115). If a product must read old ISBNs, the mod 11 rule (with X) needs a read source before it can ship.
2. **Group, publisher and title** are not read. They depend on RangeMessage, which is not archived (DEC-116). `getInfo` does not return those fields.
3. **A new GS1 prefix.** The manual says another prefix may be allocated later. If that happens, R3 changes as a minor version (C-VER-2).
4. **Manual edition.** The archived file is the 7th edition, with a page updated in 2026. If the agency publishes another edition, R4 must be checked again.
