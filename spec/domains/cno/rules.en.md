# CNO (`cno`)

> Catalog (generated, do not edit): family `check-digit-documents` · `cno.format` (consensus, cited, no contract yet), `cno.isValid` (consensus, cited, no contract yet), `cno.parse` (official, read, no contract yet)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The CNO (Cadastro Nacional de Obras) is the Receita Federal register of construction works and of the persons responsible for them. A CNO number identifies one work. It has 12 digits, shown as `XX.XXX.XXXXX/XX`. The CNO replaced the CEI for construction works (IN RFB 1.845/2018, revoked by IN RFB 2.061/2021). The 12-digit number and its check digit are kept from the CEI (`dr-a8`).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `serpro-cno` | Serpro documentation of the Cadastro Nacional de Obras (Cadastro Compartilhado da Receita Federal) | 1 | field `cno` | read | Field `cno`, "Número de inscrição da obra", size 12. Gives the length only, no check digit and no mask |
| `in-rfb-2061-2021` | IN RFB 2.061/2021 (CNO) | 1 | not read | missing | Revokes IN RFB 1.845/2018. Its text is not in `spec/evidence`: the Receita norms page is a client-side app that curl does not render, and the DOU copy was not reachable. Secondary copies exist and were not used. Blocked: needs Pietro or Brave to save the text |
| `dr-a8` | Secondary research compilation (Dec 2026), section A8 (CAEPF, CEI, CNO) | 2 | Section A8, CEI / migrated CNO part | cited | Gives the weights, the tens-plus-units step and three verified examples, and says the CNO keeps the CEI number and check digit. Tier 2 consensus. Checked for internal consistency, not as an authority |

What the sources do **not** settle: IN RFB 2.061/2021 is the norm that governs the CNO, and we have not read it. So no rule below rests on it. The check digit is the Tier 2 consensus in `dr-a8` (DEC-60). The `official` label for the check digit waits for IN RFB 2.061/2021 or another Receita text that states it.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `cno.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `cno.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `cno.parse` | parse | `(value: string) -> string` | none | `invalid_input` |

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
| `cno.R1` | After normalisation the value is exactly 12 ASCII digits | all | `serpro-cno` (field `cno`, size 12); C-NORM-7 | official | read |
| `cno.R2` | Separators are `.`, `/`, `-` and space, at any position. Any other character makes the value invalid | all | C-NORM-3, C-NORM-4 | convention | n/a |
| `cno.R3` | Check digit: weights 7,4,1,8,5,2,1,6,3,7,4 on positions 1-11; s = Σ; t = (tens digit of s) + (units digit of s); dv = (10 − (t mod 10)) mod 10. Position 12 must equal dv | isValid | `dr-a8` (A8, CEI / migrated CNO); IN RFB 2.061/2021 not read | consensus | cited |
| `cno.R4` | `format` returns `XX.XXX.XXXXX/XX` from a value that satisfies R1 and R2. It does not check R3 (C-SIG-2) | format | `dr-a8` (A8, mask); C-SIG-2 | consensus | cited |
| `cno.R5` | `parse` returns the canonical form of a value that satisfies R1 and R2. It does not check R3 | parse | C-NORM-6, C-SIG-2 | convention | n/a |

Worked example (`212345678916`, from `dr-a8`):

- R3: 2·7 + 1·4 + 2·1 + 3·8 + 4·5 + 5·2 + 6·1 + 7·6 + 8·3 + 9·7 + 1·4 = 213. s = 213: tens digit 1, units digit 3, t = 4. dv = (10 − 4) mod 10 = 6. Position 12 is `6`: valid.

## Edge cases

- `""` and `"   "`: `isValid` false; `format` and `parse` raise `invalid_input` (R1). Convention.
- `"212345678916"`, `"21.234.56789/16"`, `" 21 234 567 891 6 "`: all normalise to `212345678916` and are valid (R2, R3). Convention, C-NORM-3.
- `"21234567891"` (11 digits) and `"2123456789160"` (13 digits): invalid (R1). No padding.
- `"212345678917"`: wrong check digit. `isValid` false (R3). `format` still returns `21.234.56789/17` (R4), shape only.
- `"100000000030"`: s = 19, t = 10, t mod 10 = 0, so dv = 0 (R3). Valid.
- `"2123456789A6"`: a letter. Invalid (R2). Convention. CNO has no letters.
- Fullwidth or Arabic-Indic digits: invalid (C-NORM-4).
- A value longer than 256 characters: `isValid` false without further work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `212345678916` | isValid | true | R1, R2, R3 | secondary | `dr-a8` (A8, s = 213, dv = 6) |
| `110000000014` | isValid | true | R3 | secondary | `dr-a8` (A8, s = 15, dv = 4) |
| `512345678907` | isValid | true | R3 | secondary | `dr-a8` (A8, s = 230, dv = 7) |
| `100000000030` | isValid | true | R3 (t = 10, dv = 0) | derived | computed from R3 |
| `212345678917` | isValid | false | R3 | derived | expected check digit 6 |
| `21234567891` | isValid | false | R1 | official | `serpro-cno` (size 12) |
| `212345678916` | format | `21.234.56789/16` | R4 | derived | mask only |
| `21.234.56789/16` | parse | `212345678916` | R5 | convention | C-NORM-6 |

Round-trip properties (C-SIG-3): for every `x` with `parse(x)` ok, `parse(format(x)) == parse(x)` and `isValid(format(x)) == isValid(x)`.

## Open points

1. **IN RFB 2.061/2021 not read.** It is the norm that governs the CNO. Until its text is archived and read, R3 cannot be labelled `official`. This is the first thing to close before the Wave 2 implementation PR for `cno` (see the blocked URL note in the Sources table).
2. **Shared rule with CEI.** `cno` and `cei` use the same R3. A change to one must change the other.
3. **`cnoVinculado`** (the CNO linked to an acquirer, in the same Serpro field list, size 12) is not a separate function in v1.0 and is not checked here.
