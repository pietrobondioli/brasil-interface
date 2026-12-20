# PIS/PASEP (`pis`)

> Catalog (generated, do not edit): family `check-digit-documents` · `pis.format` (consensus, cited), `pis.generate` (consensus, cited), `pis.isValid` (consensus, cited), `pis.parse` (consensus, cited)
>
> PT-BR is normative (C-DOC-1). Both files carry the same rule ids.

## What it is

The PIS/PASEP number is an 11-digit number for a worker. It is shown as `XXX.XXXXX.XX-X`, for example `100.27230.88-8`. The last digit is a check digit. The secondary compilation (`dr-a6`) treats NIT, PIS and PASEP as one 11-digit pattern. It also says the mandatory NIS fields in eSocial Simplificado were removed after Lei 14.534/2023, in favour of the CPF.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `siprev-rv03` | SIPREV, Regras de Validação v1.14, RV_03 (Dataprev/INSS) | 1 | RV_03; page not captured | cited | Gives the mod 11 algorithm (per `dr-a6`). Not read by us. Its Tier 1 label rests on the secondary compilation, which cites a GitHub index of official sources |
| `ans-sib-xml-2019` | ANS, Algoritmos, Aplicativo de carga SIB-XML (17/01/2019) | 1 | Section 7, PIS/PASEP; page not captured | cited | Conflict: the source list marks it `read`, but the section 7 text was not extracted from the PDF (the secondary compilation says so). Kept at `cited` until settled (Open points) |
| `dr-a6` | Secondary research compilation (Dec 2026), section A6 (PIS / PASEP / NIT / NIS) | 2 | Section A6 | read | Weights, remainder rule, the all-same sentence (wrong, see Open points), five examples (cited to a URL we could not resolve), DF placeholder `13333333332` (cited to an eSocial article, not the DF manual) |

What the sources do **not** settle: the text of RV_03 and of ANS section 7 (we have neither), and any Tier 1 rule for the all-zero number. No Tier 1 source rejects it; the ANS code accepts it (`ans-sib-xml-2019`).

Wrong citations, not to be used: Caixa GRRF layout 028 (an FGTS layout; service name only) and INSS page 030 (service name only). Use SIPREV RV_03 instead.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `pis.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `pis.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `pis.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `pis.generate` | generate | `(options?) -> string` | `formatted: bool = false` (catalog lists none, see Open points) | none |

## Normalisation

- C-NORM-1 to C-NORM-4, C-NORM-7 and C-NORM-8 apply.
- Separators (C-NORM-3): `.`, `-`, ASCII space. We do not strip "all non-digits" (see Open points on the ANS code).
- Alphabet: ASCII digits `0`-`9` only. No letters.
- Length: exactly 11 after normalisation. No padding: `"1002723088"` is not padded.
- Canonical form: 11 digits, `10027230888`.
- Display mask: `XXX.XXXXX.XX-X` (groups of 3, 5, 2 and 1 digits).

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `pis.R1` | After normalisation the value is exactly 11 ASCII digits. Any other length or character makes it invalid | all | `siprev-rv03` and `dr-a6` (11 digits); `ans-sib-xml-2019` §7 (length 11); C-NORM-1 to C-NORM-7 | consensus | cited |
| `pis.R2` | Separators are `.`, `-` and space, at any position and any number of times. Any other character makes the value invalid | all | C-NORM-3 (DEC-11) | convention | n/a |
| `pis.R3` | s = Σ dᵢ × wᵢ over digits 1 to 10, with weights w = 3, 2, 9, 8, 7, 6, 5, 4, 3, 2. Digit 11 is not in the sum | isValid, generate | `siprev-rv03` (A6); `ans-sib-xml-2019` §7 | consensus | cited |
| `pis.R4` | r = s mod 11. DV = 0 if r is 0 or 1. Otherwise DV = 11 − r. The full map is in the table below | isValid, generate | `siprev-rv03` (A6); `ans-sib-xml-2019` §7 | consensus | cited |
| `pis.R5` | Digit 11 must equal DV from R4. Otherwise the value is invalid | isValid | `siprev-rv03` (A6) | consensus | cited |
| `pis.R6` | `00000000000` is invalid. It passes R3 to R5 (s = 0, DV = 0), and only this rule rejects it | isValid, generate | DEC-62; C-PROV-1 (convention) | convention | n/a |
| `pis.R7` | format returns `XXX.XXXXX.XX-X` for a value that passes R1 and R2. It does not check R3 to R6 (C-SIG-2) | format | C-SIG-2, C-NORM-6; mask from `dr-a6` | consensus | cited |
| `pis.R8` | parse returns the canonical form (11 digits) for a value that passes R1 and R2. It does not check R3 to R6 | parse | C-SIG-2, C-NORM-6 | convention | n/a |
| `pis.R9` | generate returns a value that passes R1 and R3 to R6, so never `00000000000`. The 10 base digits are uniform random. Canonical form unless `formatted: true`. Test data only (C-SIG-5) | generate | C-SIG-5, C-NORM-6 | convention | n/a |

Remainder map for R4, written in full:

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DV | 0 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

Worked example (`100.27230.88-8`):

- Digits 1 to 10: 1, 0, 0, 2, 7, 2, 3, 0, 8, 8. Products: 3, 0, 0, 16, 49, 12, 15, 0, 24, 16.
- s = 135. r = 135 mod 11 = 3. DV = 11 − 3 = 8.
- Digit 11 is 8: valid.

Worked example on the r < 2 branch (`00000000140`, derived):

- s = 3·1 + 2·4 = 11. r = 0. DV = 0 (not 11). Digit 11 is 0: valid.
- `00000000060`: s = 12, r = 1, DV = 0 (not 10). Valid.

## Edge cases

- `""` and `"   "`: `isValid` false. `format` and `parse` raise `invalid_input` (R1). Convention.
- `"100.27230.88-8"`, `"10027230888"`, `" 100.27230.88-8 "`, `"100 27230 88 8"`: all normalise to `10027230888` and are valid (R2). Convention.
- `"100/27230/88-8"`: `/` is not a PIS separator, so the value is invalid (R2). Convention.
- Any letter, for example `"1002723088A"`: invalid (R1). Upper or lower case makes no difference.
- Fullwidth digits (`１００２７２３０８８８`) or Arabic-Indic digits: invalid (C-NORM-4).
- `"1002723088"` (10 digits) or `"100272308880"` (12 digits): invalid (R1). No padding, no truncation.
- `"00000000000"`: `isValid` is false by R6. `format` still returns `000.00000.00-0` (R7, shape only).
- All-same strings `11111111111` to `99999999999`: only `00000000000` passes R3 to R5. For d = 1 to 9 the string `ddddddddddd` has DV = 6, 1, 7, 2, 8, 3, 9, 4, 0 (s = 49d), but its 11th digit is d, so it fails R5.
- Leading zeros count: `"00000000140"` is valid (C-NORM-1).
- A value longer than 256 characters: `isValid` is false without further work (C-NORM-8).
- `"13333333332"` (the DF placeholder from `dr-a6`) passes R3 to R5 and `isValid` returns true. The same digits are `133.33333.33-2`. No source says to reject it (Open points).
- `format` and `parse` do not check check digits (C-SIG-2): `format("12345678901")` returns `123.45678.90-1` although the check digit is wrong.
- The issuing body (INSS or Caixa) is not inferred from the first digits. `dr-a6` calls that inference heuristic only. No function does it.

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `100.27230.88-8` | isValid | true | R1-R5 | secondary | `dr-a6` example (s = 135, r = 3) |
| `012.34567.89-7` | isValid | true | R1-R5 | secondary | `dr-a6` example (s = 202, r = 4) |
| `120.12345.67-2` | isValid | true | R1-R5 | secondary | `dr-a6` example (s = 119, r = 9) |
| `133.33333.33-2` | isValid | true | R1-R5 | secondary | `dr-a6` example (s = 141, r = 9) |
| `170.33259.50-4` | isValid | true | R1-R5 | secondary | `dr-a6` example (s = 150, r = 7) |
| `13333333332` | isValid | true | R1-R5 | derived | DF placeholder from `dr-a6`; same digits as `133.33333.33-2` |
| `00000000140` | isValid | true | R4 (r = 0) | derived | s = 11, r = 0, DV 0 |
| `00000000060` | isValid | true | R4 (r = 1) | derived | s = 12, r = 1, DV 0 |
| `12345678900` | isValid | true | R1-R5 | derived | s = 231, r = 0, DV 0 (computed) |
| `10000000008` | isValid | true | R1-R5 | derived | s = 3, r = 3, DV 8 (computed) |
| `11111111116` | isValid | true | R1-R5 | derived | s = 49, r = 5, DV 6 (computed) |
| `98765432103` | isValid | true | R1-R5 | derived | s = 239, r = 8, DV 3 (computed) |
| `00000000000` | isValid | false | R6 (passes R3-R5) | convention | DEC-62 |
| `11111111111` | isValid | false | R5 | derived | DV must be 6 |
| `10027230889` | isValid | false | R5 | derived | DV must be 8 |
| `1002723088` | isValid | false | R1 | convention | C-NORM-7 |
| `100/27230/88-8` | isValid | false | R2 | convention | C-NORM-3 |
| `10027230888` | format | `100.27230.88-8` | R7 | derived | mask |
| `12345678901` | format | `123.45678.90-1` | R7 | convention | C-SIG-2 (check digit wrong, format still works) |
| `1002723088` | format | error `invalid_input` | R1 | convention | C-NORM-7 |
| `100.27230.88-8` | parse | `10027230888` | R8 | convention | C-NORM-6 |
| none | generate | 11 digits, `isValid` true, not `00000000000` | R9 | model | property (oracle) |
| `{formatted: true}` | generate | matches `^\d{3}\.\d{5}\.\d{2}-\d$` and `isValid` true | R9 | model | property |

Round-trip properties (C-SIG-3): for every `x` where `parse(x)` succeeds, `parse(format(x)) == parse(x)` and `isValid(format(x)) == isValid(x)`. For every draw, `isValid(generate()) == true`.

## Open points
1. **All-zero or all-same (DEC-62 against `dr-a6`).** DEC-62 says reject all-zero. `dr-a6` says "00000000000 (e dígitos todos iguais)". The arithmetic shows that sentence is wrong as an explanation: a string of one digit d repeated 11 times has s = 49d, so only d = 0 gives s = 0. Other all-same strings already fail R5. "Reject all-zero" and "reject all-same" give the same output. R6 is written as all-zero, which is the exact rule. Open: is the wording right? The `dr-a6` explanation is not repeated here.
2. **All-zero is rejected by product choice (DEC-62).** The ANS code accepts it (`ans-sib-xml-2019`); this library does not.
3. **Which citation is read.** DEC-62 picks SIPREV RV_03. We have not read it, and its Tier 1 label rests on the secondary compilation. For ANS section 7, the source list says read, but the text was not extracted. Open: settle this before the `official` label is final.
4. **ANS non-digit stripping.** The ANS code is reported to strip all non-digits (`ans-sib-xml-2019`). That conflicts with C-NORM-3 and DEC-11, which this doc follows.
5. **`format` and `parse` accept `00000000000`.** They check shape only (C-SIG-2); only `isValid` rejects it, and `generate` never returns it.
6. **DF placeholder `13333333332`.** It passes R3 to R5, so `isValid` returns true. `dr-a6` says the DF manual documents it as a fictitious default for workers without NIS. The compilation cites an eSocial article for this, not the DF manual. Open: accept it as valid (current behaviour), or reject it as a known placeholder? No source says to reject it.
7. **`generate` option.** The catalog lists no options for `pis.generate`. This doc adds `formatted: bool = false` from C-NORM-6. Open: is this option right?
8. **Unsourced vectors.** The examples in `dr-a6` cite a URL we could not resolve, and two are labelled "vetor de ouro" with no source. They are kept as `secondary` only.
