# CEI (`cei`)

> Catalog (generated, do not edit): family `check-digit-documents` · `cei.format` (consensus, cited, no contract yet), `cei.isValid` (consensus, cited, no contract yet), `cei.parse` (consensus, cited, no contract yet)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The CEI (Cadastro Específico do INSS) is the register of construction works and of persons who are not registered in the CNPJ but carry out economic activity in civil construction. It has 12 digits, shown as `XX.XXX.XXXXX/XX`. IN RFB 1.828/2018 (art. 23) keeps the CEI in use side by side with the CAEPF during the transition, and the CNO took over the works of civil construction (see `cno`). The 12-digit number and its check digit are the same as the CNO's (`dr-a8`).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `in-rfb-1828-2018` | IN RFB 1.828/2018 (CAEPF), amended by IN RFB 1.907/2019 | 1 | art. 23 | read | Mentions the CEI only for coexistence with the CAEPF. Gives no number format and no check-digit rule |
| `dr-a8` | Secondary research compilation (Dec 2026), section A8 (CAEPF, CEI, CNO) | 2 | Section A8, CEI / migrated CNO part | cited | Gives the weights, the tens-plus-units step and three verified examples. Tier 2 consensus. Checked for internal consistency, not as an authority |

What the sources do **not** settle: no Tier 1 text we read states the CEI number format or its check digit. The check digit is the Tier 2 consensus in `dr-a8` (DEC-60). The `official` label waits for a Receita text that states it.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cei.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `cei.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `cei.parse` | parse | `(value: string) -> string` | none | `invalid_input` |

## Normalisation

- C-NORM-1, C-NORM-4, C-NORM-6, C-NORM-7 apply. C-NORM-5 does not (digits only).
- Separators (C-NORM-3): `.`, `/`, `-` and ASCII space, at any position, any number of times.
- Alphabet: ASCII digits `0`-`9` only.
- Length: exactly 12 after normalisation. No padding.
- Canonical form: 12 digits, `212345678916`.
- Display mask: `XX.XXX.XXXXX/XX`, with `X` standing for one digit.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `cei.R1` | After normalisation the value is exactly 12 ASCII digits | all | `dr-a8` (A8, 12 digits); C-NORM-7 | consensus | cited |
| `cei.R2` | Separators are `.`, `/`, `-` and space, at any position. Any other character makes the value invalid | all | C-NORM-3, C-NORM-4 | convention | n/a |
| `cei.R3` | Check digit: weights 7,4,1,8,5,2,1,6,3,7,4 on positions 1-11; s = Σ; t = (tens digit of s) + (units digit of s); dv = (10 − (t mod 10)) mod 10. Position 12 must equal dv | isValid | `dr-a8` (A8, CEI / migrated CNO) | consensus | cited |
| `cei.R4` | `format` returns `XX.XXX.XXXXX/XX` from a value that satisfies R1 and R2. It does not check R3 (C-SIG-2) | format | `dr-a8` (A8, mask); C-SIG-2 | consensus | cited |
| `cei.R5` | `parse` returns the canonical form of a value that satisfies R1 and R2. It does not check R3 | parse | C-NORM-6, C-SIG-2 | convention | n/a |

Worked example (`212345678916`, from `dr-a8`):

- R3: 2·7 + 1·4 + 2·1 + 3·8 + 4·5 + 5·2 + 6·1 + 7·6 + 8·3 + 9·7 + 1·4 = 213. s = 213: tens digit 1, units digit 3, t = 4. dv = (10 − 4) mod 10 = 6. Position 12 is `6`: valid.

## Edge cases

- `""` and `"   "`: `isValid` false; `format` and `parse` raise `invalid_input` (R1). Convention.
- `"212345678916"`, `"21.234.56789/16"`, `" 21 234 567 891 6 "`: all normalise to `212345678916` and are valid (R2, R3). Convention, C-NORM-3.
- `"21234567891"` (11 digits) and `"2123456789160"` (13 digits): invalid (R1). No padding.
- `"212345678917"`: wrong check digit. `isValid` false (R3). `format` still returns `21.234.56789/17` (R4), shape only.
- `"100000000030"`: s = 19, t = 1 + 9 = 10, t mod 10 = 0, so dv = 0 (R3). Valid. The `dv = 0` branch is reached through `t` being a multiple of 10.
- `"212345678916"` with a letter, e.g. `"2123456789A6"`: invalid (R2). Convention.
- Fullwidth digits or Arabic-Indic digits: invalid (C-NORM-4).
- A value longer than 256 characters: `isValid` false without further work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `212345678916` | isValid | true | R1, R2, R3 | secondary | `dr-a8` (A8, s = 213, dv = 6) |
| `110000000014` | isValid | true | R3 | secondary | `dr-a8` (A8, s = 15, dv = 4) |
| `512345678907` | isValid | true | R3 | secondary | `dr-a8` (A8, s = 230, dv = 7) |
| `100000000030` | isValid | true | R3 (t = 10, dv = 0) | derived | computed from R3 |
| `212345678917` | isValid | false | R3 | derived | expected check digit 6 |
| `21234567891` | isValid | false | R1 | convention | C-NORM-7 |
| `212345678916` | format | `21.234.56789/16` | R4 | derived | mask only |
| `21.234.56789/16` | parse | `212345678916` | R5 | convention | C-NORM-6 |

Round-trip properties (C-SIG-3): for every `x` with `parse(x)` ok, `parse(format(x)) == parse(x)` and `isValid(format(x)) == isValid(x)`.

## Open points

1. **Tier 1 text.** The CEI number format and check digit (R3) rest on `dr-a8` only. IN RFB 1.828/2018 does not state them. Until a Tier 1 text does, the function is `consensus` and cannot be labelled `official`. Blocks only the `official` label, not shipping.
2. **Shared rule with CNO.** `cei` and `cno` use the same R3. A change to one must change the other, so their docs are kept in step.
3. **Scope.** The CEI is kept in use only during the transition in IN RFB 1.828/2018 art. 23. Whether a CEI issued before that date is still in circulation is not checked here.
