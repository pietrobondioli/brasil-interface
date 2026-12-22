# CAEPF (`caepf`)

> Catalog (generated, do not edit): family `check-digit-documents` · `caepf.format` (consensus, cited, no contract yet), `caepf.isValid` (consensus, cited, no contract yet), `caepf.parse` (consensus, cited, no contract yet)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The CAEPF (Cadastro de Atividade Econômica da Pessoa Física) is the Receita Federal register of the economic activity of a natural person who is exempt from CNPJ (IN RFB 1.828/2018, art. 2). It replaced the CEI for individuals (IN RFB 1.828/2018, art. 1 and the coexistence rule in art. 23). Each CAEPF number has 14 digits, shown as `XXX.XXX.XXX/XXX-XX`, and is linked to exactly one CPF (art. 10). A natural person may hold more than one CAEPF (art. 9).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `in-rfb-1828-2018` | IN RFB 1.828/2018 (CAEPF), amended by IN RFB 1.907/2019 | 1 | art. 2, 9, 10 | read | Text read from the browser rendering of the Receita norms page. It gives no number format and no check-digit rule. Art. 10: one CPF per CAEPF. It does not support the `+12 mod 100` offset in `dr-a8` |
| `dr-a8` | Secondary research compilation (Dec 2026), section A8 (CAEPF, CEI, CNO) | 2 | Section A8, CAEPF part | cited | Gives the two check-digit steps and the offset, with three verified examples. Tier 2 consensus. Checked for internal consistency, not as an authority |

What the sources do **not** settle: no Tier 1 text we read states the number format, the check-digit weights or the offset. Every algorithm here is the Tier 2 consensus in `dr-a8` (DEC-60). The `official` label waits for a Receita text that states them.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `caepf.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `caepf.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `caepf.parse` | parse | `(value: string) -> string` | none | `invalid_input` |

## Normalisation

- C-NORM-1, C-NORM-4, C-NORM-6, C-NORM-7 apply. C-NORM-5 does not (digits only).
- Separators (C-NORM-3): `.`, `/`, `-` and ASCII space, at any position, any number of times.
- Alphabet: ASCII digits `0`-`9` only. No letters.
- Length: exactly 14 after normalisation. No padding.
- Canonical form: 14 digits, `12345678900100`.
- Display mask: `XXX.XXX.XXX/XXX-XX`, with `X` standing for one digit.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `caepf.R1` | After normalisation the value is exactly 14 ASCII digits | all | `dr-a8` (A8, CAEPF 14 digits); C-NORM-7 | consensus | cited |
| `caepf.R2` | Separators are `.`, `/`, `-` and space, at any position. Any other character makes the value invalid | all | C-NORM-3, C-NORM-4 | convention | n/a |
| `caepf.R3` | Positions 1-9 are the nine base digits of a CPF. The CPF check digits are not part of the CAEPF and are not checked. Positions 10-12 are a sequence and are not checked | none | `in-rfb-1828-2018` art. 10; `dr-a8` (A8) | consensus | cited |
| `caepf.R4` | DV1: weights 6,7,8,9,2,3,4,5,6,7,8,9 on positions 1-12; s1 = Σ; r1 = s1 mod 11; dv1 = 0 if r1 = 10, else r1 | isValid | `dr-a8` (A8, first step) | consensus | cited |
| `caepf.R5` | DV2: weights 5,6,7,8,9,2,3,4,5,6,7,8,9 on positions 1-12 followed by dv1; s2 = Σ; r2 = s2 mod 11; dv2 = 0 if r2 = 10, else r2 | isValid | `dr-a8` (A8, second step) | consensus | cited |
| `caepf.R6` | Positions 13-14 are the two digits of (dv1 × 10 + dv2 + 12) mod 100. The `+ 12` offset is stated only by `dr-a8` | isValid | `dr-a8` (A8, final step) | consensus | cited |
| `caepf.R7` | `format` returns `XXX.XXX.XXX/XXX-XX` from a value that satisfies R1 and R2. It does not check R4 to R6 (C-SIG-2) | format | `dr-a8` (A8, mask); C-SIG-2 | consensus | cited |
| `caepf.R8` | `parse` returns the canonical form of a value that satisfies R1 and R2. It does not check R4 to R6 | parse | C-NORM-6, C-SIG-2 | convention | n/a |

Remainder map for R4 and R5 (no default is assumed):

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dv | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 0 |

Worked example (`123.456.789/001-00`, from `dr-a8`):

- R4: 1·6 + 2·7 + 3·8 + 4·9 + 5·2 + 6·3 + 7·4 + 8·5 + 9·6 + 0·7 + 0·8 + 1·9 = 239. r1 = 239 mod 11 = 8. dv1 = 8.
- R5: positions 1-12 are `123456789001`, then dv1 = 8. s2 = 305, r2 = 8, dv2 = 8.
- R6: (8 · 10 + 8 + 12) mod 100 = 100 mod 100 = 0. Positions 13-14 are `00`: valid.

## Edge cases

- `""` and `"   "`: `isValid` false; `format` and `parse` raise `invalid_input` (R1). Convention.
- `"123.456.789/001-00"`, `"12345678900100"`, `" 123 456 789 001 00 "`: all normalise to `12345678900100` and are valid (R2, R4 to R6).
- A separator in any position is allowed, so `"123.456.789/001-00"` and `"123456789-0010/0"` (in the wrong places) normalise the same way (R2). Convention, C-NORM-3.
- `"123_456_789_001_00"` or any other character outside the separator set: invalid (R2). Convention.
- `"1234567890010"` (13 digits) and `"123456789001000"` (15 digits): invalid (R1). No padding, no truncation.
- `"１２３４５６７８９００１００"` (fullwidth digits) or Arabic-Indic digits: invalid (C-NORM-4).
- `"12345678900101"`: a wrong check digit. `isValid` false (R6). `format` still returns `123.456.789/001-01` (R7), shape only.
- `"00000000000616"`: r1 = 10, so dv1 = 0 (R4). Valid. The `r = 10` branch is the only one where the rule maps to 0.
- `"00000000001842"`: r2 = 10, so dv2 = 0 (R5). Valid.
- `"123456789001"` (12 digits, no check digits): invalid (R1). A CEI-length value is not a CAEPF.
- A value longer than 256 characters: `isValid` false without further work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `123.456.789/001-00` | isValid | true | R1, R2, R4 to R6 | secondary | `dr-a8` (A8, `12345678900100`: dv1 = 8, dv2 = 8, 88 + 12 = 100 → 00) |
| `111.444.777/001-54` | isValid | true | R4 to R6 | secondary | `dr-a8` (A8, `11144477700154`: 42 + 12 = 54) |
| `280.012.389/002-36` | isValid | true | R4 to R6 | secondary | `dr-a8` (A8, `28001238900236`: 24 + 12 = 36) |
| `000.000.000/006-16` | isValid | true | R4 (r1 = 10, dv1 = 0) | derived | computed from R4 to R6 |
| `000.000.000/018-42` | isValid | true | R5 (r2 = 10, dv2 = 0) | derived | computed from R4 to R6 |
| `123.456.789/001-01` | isValid | false | R6 | derived | final two digits must be `00` |
| `123.456.789/001-01` | format | `123.456.789/001-01` | R7 | derived | mask only |
| `12345678900101` | parse | `12345678900101` | R8 | convention | C-NORM-6 |
| `123456789001` | isValid | false | R1 | convention | C-NORM-7 |
| `123456789001` | format | `invalid_input` | R1 | convention | C-NORM-7 |

Round-trip properties (C-SIG-3): for every `x` with `parse(x)` ok, `parse(format(x)) == parse(x)` and `isValid(format(x)) == isValid(x)`.

## Open points

1. **Tier 1 text.** No Receita text we read states the CAEPF number format, the two check-digit steps or the `+ 12` offset (R4 to R6). Until one does, the function is `consensus` and cannot be labelled `official`. Blocks only the `official` label, not shipping.
2. **The `+ 12` offset.** The only support is `dr-a8`, which is itself a compilation. It is the least certain part of this doc. A check against a real CAEPF number would settle it.
3. **The `r = 10` branch** (dv = 0) is stated only by `dr-a8`. The three verified examples in `dr-a8` do not exercise it. The two derived examples above do.
4. **CPF link.** Whether a CAEPF must belong to a real CPF base is not checked. The CPF link is an administrative fact (IN RFB 1.828/2018 art. 10), not a number rule.
