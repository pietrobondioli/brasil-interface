# Brazilian Passport (`passport`)

> Catalog (generated, do not edit): family `legal-and-registries` · `passport.format` (consensus, read), `passport.generate` (consensus, read), `passport.isValid` (consensus, read), `passport.parse` (consensus, read)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

The Brazilian passport number is the number printed in the booklet, near the barcode on the signature page. The Federal Police issue the passport. The number has two letters, called the series, followed by six digits. It changes with each issue, because it is generated when the Casa da Moeda personalises the booklet. The number alone has no check digit. The mathematical check exists only in the ICAO MRZ (machine-readable zone), and this document does not do it (DEC-60).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `pf-faq-passaporte` | Federal Police, passport FAQ: "Número do passaporte: onde fica e outras informações" | 1 | Answer on the number: "composed of two letters ... and six subsequent digits" | read | States the structure and the example `CS265436`. Does not say which letters are used as the series, or whether there is a check digit |
| `dr-a13` | Secondary research compilation (Dec 2026), section A13 (passport) | 2 | Section A13: regex `^[A-Z]{2}\d{6}$`; "has no check digit"; ICAO MRZ | read | Cites secondary technical documentation. Checked for internal consistency, not as an authority |

What the sources do **not** settle: the valid series letters. The FAQ does not list the series, and `dr-a13` accepts any letter from A to Z. They also do not settle a future format, if the Federal Police change the numbering.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `passport.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `passport.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `passport.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `passport.generate` | generate | `() -> string` | none | none |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-5 and C-NORM-7 apply.
- Separators (C-NORM-3): only the ASCII space, at any position. Hyphen and slash are invalid characters.
- Case (C-NORM-5): ASCII letters `a`-`z` become upper case before the other checks. `fh123456` becomes `FH123456`.
- Alphabet: ASCII letters `A`-`Z` in the first two positions and ASCII digits `0`-`9` in the last six.
- Length: exactly 8 characters after normalisation. No padding (C-NORM-7).
- Canonical form: 8 characters, no spaces, upper case. Example: `FH123456`. There is no display mask (the booklet prints the number without a separator).

## Rules

| Id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `passport.R1` | After normalisation the number has 8 characters, with six digits in places 3 to 8. Other lengths and other digit places are invalid | all | `pf-faq-passaporte` (answer on the number: "two letters ... six digits") | official | read |
| `passport.R2` | Only if R1 holds: the letters in places 1 and 2 are ASCII `A` to `Z`. Any other character in those places (a symbol, a newline, a digit, an accented letter) gives R2 | all | `dr-a13` (section A13: `^[A-Z]{2}\d{6}$`) | consensus | read |
| `passport.R3` | The number has no check digit, so no digit arithmetic is done on it | all | `dr-a13` (section A13: "has no check digit") | consensus | read |
| `passport.R4` | The ICAO MRZ checksum is not checked. It needs the full MRZ, which this library does not receive (DEC-60) | all | `dr-a13` (section A13: MRZ) | convention | n/a |
| `passport.R5` | `format` and `parse` return the 8-character canonical form when R1 and R2 hold | format, parse | C-NORM-6; C-SIG-2 | convention | n/a |
| `passport.R6` | `isValid` returns `true` when R1 and R2 hold, and `false` otherwise | isValid | R1, R2; C-SIG-1 | convention | n/a |
| `passport.R7` | `generate` draws two letters from `A` to `Z` and six digits. The generated value always passes `isValid` | generate | R1, R2, R6 | convention | n/a |

Rule order: rules are checked in number order, and the first one that fails is reported. So `FH12345A` gives `passport.R1`, as in the source example, and `F123456` gives `passport.R1` although R2 also fails.

## Edge cases

- `""` and `"   "`: `isValid` false; `format` and `parse` raise `invalid_input` (R1). Convention.
- `"AB 123456"`: valid. The space is a separator (C-NORM-3), and the value becomes `AB123456`.
- `"AB-123456"`: invalid. A hyphen is not a passport separator (C-NORM-3).
- `"F1234567"`: invalid (R2). Only one letter, and the second position is a digit.
- `"1H123456"`: invalid (R2). A digit in the first letter's place.
- `"ÉH123456"`: invalid (R2). Only ASCII counts (C-NORM-5).
- `"FH12345"` and `"FH1234567"`: invalid (R1).
- `"OO000000"`: valid. The `O` is an ASCII letter, and R2 does not exclude letters. If the Federal Police exclude some series letter, R2 changes as a minor version (C-VER-2).
- A value of more than 256 characters: `isValid` false without more work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `CS265436` | isValid | true | R1, R2, R6 | official | `pf-faq-passaporte` (example in the FAQ itself) |
| `FH123456` | isValid | true | R1, R2, R6 | secondary | `dr-a13` (example in section A13) |
| `fh123456` | isValid | true | R2, R6 | derived | upper case by C-NORM-5 |
| `FH 123456` | parse | `FH123456` | R5 | derived | the space is a separator (C-NORM-3) |
| `FH123456` | format | `FH123456` | R5 | derived | canonical form |
| `FH12345` | isValid | false | R1 | derived | 5 digits |
| `F1234567` | isValid | false | R2 | derived | one letter only |
| `1H123456` | isValid | false | R2 | derived | digit in the first position |
| `FH12345A` | isValid | false | R1 | derived | letter at the end |
| `F123456` | isValid | false | R1 | derived | R1 before R2 (R2 also fails) |
| `FH123456` | generate | any value that passes `isValid` | R7 | convention | property: `isValid(generate())` is always `true` |

Property (C-SIG-3): for every `x` where `parse(x)` succeeds, `parse(format(x)) == parse(x)` and `isValid(format(x)) == isValid(x)`.

## Open points

1. **Series letters.** R2 accepts all of `A` to `Z`, as `dr-a13` does. The FAQ we read does not list the series. Next step: find a Federal Police source that lists the series in use.
2. **MRZ checksum** (R4). It stays outside the library until a function receives the full MRZ.
3. **Change of numbering.** If the Federal Police change the format, R1 changes as a minor version (C-VER-2). The rule covers the booklet number, not the MRZ number.
