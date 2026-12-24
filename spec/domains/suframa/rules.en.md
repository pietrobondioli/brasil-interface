# SUFRAMA registration (`suframa`)

> Catalog (generated, do not edit): family `check-digit-documents` · `suframa.format` (consensus, read), `suframa.generate` (consensus, read), `suframa.isValid` (consensus, read), `suframa.parse` (consensus, read)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The SUFRAMA registration (Inscrição SUFRAMA) identifies a company that gets the tax benefits of the Zona Franca de Manaus. It is a numeric field of 9 positions, `AANNNNNND`, where the last digit is a check digit. A value of 8 digits is left-padded with one `0` to 9. The value cannot start with `00`. The check digit is modulus 11 with its own weights (R5).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `dr-a12` | Secondary research compilation (Dec 2026), A12 SUFRAMA and professional registries | 2 | Section A12 | read | Gives the field (8 or 9 positions, left zero-padding, `00` prefix forbidden), the weights [9, 8, 7, 6, 5, 4, 3, 2], the remainder rule and three worked examples. It says the layouts are Tier 1 but cites them only through NT 2026.002. Checked for internal consistency, not as an authority. |
| `nfe-nt-2026-002` | NF-e NT 2026.002 (Reforma Tributária; SUFRAMA field) | 1 | Not found | unconfirmed | Searched. No NF-e technical note 2026.002 on SUFRAMA was found (`spec/evidence/index.json`, reason recorded). `dr-a12` names it for the `Rejeição 1186` (invalid check digit) and for the arts. 451 and 466 of LC 214/2025. No rule here depends on it. |

What the sources do **not** settle: whether the rule comes from an act of SUFRAMA or the Receita (no such act was read), what the layouts say about the field (the NT was not found), and whether an 8-digit value is accepted as input or only as stored data.

Wrong citations, do not re-add: `NT 2026.002` as the source for the SUFRAMA field. The text we searched for is not in the evidence.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `suframa.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `suframa.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `suframa.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `suframa.generate` | generate | `() -> string` | none | none |

`format` and `parse` return the same value, because the sources give no mask (open point 3).

## Normalisation

- Trim only (C-NORM-2). No separator is accepted: the sources give none (C-NORM-3 does not apply).
- Alphabet: ASCII digits `0`-`9` only (C-NORM-4).
- Length: 8 or 9 characters after trim (R1). No other length (C-NORM-7).
- Canonical form: 9 digits (R3), for example `012345678`.
- Display mask: none in the sources.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `suframa.R1` | After trim, the value has 8 or 9 ASCII digits. Another length, or an ASCII letter, makes it invalid; any other character is a symbol (R2) | all | `dr-a12` (A12: "8 ou 9 posições") | consensus | read |
| `suframa.R2` | There are no separators. A dot, a hyphen, a space or any other symbol inside the value makes it invalid | all | C-NORM-3; `dr-a12` (no separator in the field) | convention | - |
| `suframa.R3` | Canonical form: 9 digits. An 8-digit value is left-padded with one `0` (`12345678` becomes `012345678`) | format, parse, isValid, generate | `dr-a12` (A12: "preenchidos com 0 à esquerda") | consensus | read |
| `suframa.R4` | The canonical form does not start with `00`. Such a value is invalid, even when R5 holds | isValid, format, parse, generate | `dr-a12` (A12: "vedado o prefixo 00") | consensus | read |
| `suframa.R5` | Check digit DV (position 9): weights 9, 8, 7, 6, 5, 4, 3, 2 on the first 8 digits; s = sum of digit × weight; r = s mod 11; DV = 0 if r < 2, else 11 − r. Full map: r = 0 → 0, 1 → 0, 2 → 9, 3 → 8, 4 → 7, 5 → 6, 6 → 5, 7 → 4, 8 → 3, 9 → 2, 10 → 1 | isValid, generate | `dr-a12` (A12: weights, `dv = 0 se r < 2, ou 11 - r`); three worked examples there | consensus | read |
| `suframa.R6` | `isValid` is `true` if and only if R1, R3, R4 and R5 hold. It never raises an error because of the value (C-SIG-1) | isValid | C-SIG-1; R1-R5 | convention | - |
| `suframa.R7` | `format` and `parse` return the canonical form (R3) of a value that meets R1, R2 and R4. They do not check R5 (C-SIG-2). Any other value raises `invalid_input` | format, parse | C-SIG-2; C-SIG-4 | convention | - |
| `suframa.R8` | `generate` draws the first 8 digits uniformly, with the first two not both `0`, then computes DV (R5). The result is in canonical form and `isValid` is `true` for it. It is test data only (C-SIG-5) | generate | `dr-a12` (R4, R5); C-SIG-5 | convention | - |

Worked example (R5), `200123459`: digits 2 0 0 1 2 3 4 5, weights 9 8 7 6 5 4 3 2. s = 18 + 0 + 0 + 6 + 10 + 12 + 12 + 10 = 68. r = 68 mod 11 = 2. DV = 11 − 2 = 9. Position 9 is `9`: it matches.

## Edge cases

- `""` and `"   "`: `isValid` gives `false`; `format` and `parse` raise `invalid_input` (R1, C-SIG-1). Convention.
- `"12345678"` (8 digits): valid shape. Canonical `012345678`. Its DV is 8, but R5 gives 9: `isValid` is `false`. The 8-digit input form is decided in DEC-291.
- `"200123459"`: valid (R5). `"200123450"`: DV 0 is not 9: invalid (R5).
- `"001234560"` (prefix `00`): invalid in isValid, format and parse (R4), even if the DV is right.
- `"1234567890"` (10 digits) and `"12345678A"`: invalid (R1). No padding beyond 9 (C-NORM-7).
- `"20.012.345-9"`: invalid (R2). No separator is removed.
- A value over 256 characters: `isValid` gives `false` (C-NORM-8).
- Full-width digits: invalid (C-NORM-4).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `200123459` | isValid | true | R1, R5, R6 | secondary | `dr-a12`, worked example 1 (`s=68, r=2 → 9`) |
| `010234560` | isValid | true | R5, R6 | secondary | `dr-a12`, worked example 2 (`s=78, r=1 → 0`) |
| `600100235` | isValid | true | R5, R6 | secondary | `dr-a12`, worked example 3 (`s=72, r=6 → 5`) |
| `200123450` | isValid | false | R5 | derived | DV is 9, not 0 |
| `12345678` | format | `012345678` | R3, R7 | derived | left zero-padding |
| `12345678` | isValid | false | R3, R5 | derived | DV expected 9, value has 8 |
| `001234560` | isValid | false | R4 | derived | `00` prefix |
| `001234560` | format | error `invalid_input` | R4, R7 | convention | `00` prefix |
| `001234560` | parse | error `invalid_input` | R4, R7 | convention | `00` prefix |
| `1234567890` | format | error `invalid_input` | R1, R7 | convention | length 10 |
| `generate()` | generate | 9 digits, `isValid` true, no `00` prefix | R3, R4, R5, R8 | model | property (oracle) |

## Open points

1. **No Tier 1 act read.** The rules rest on the compilation `dr-a12` (Tier 2, consensus). To move to `official`, the SUFRAMA or Receita text that fixes the field has to be read and archived. Until then the provenance is `consensus` (DEC-60, DEC-147).
2. **NT 2026.002 not found.** `nfe-nt-2026-002` is `missing` in `spec/evidence/index.json`. The NF-e note that `dr-a12` names for the field and for `Rejeição 1186` was not located. Open: the right note id, if one exists.
3. **Settled (DEC-290): `format` and `parse` are the same.** The sources give no mask, so both return the canonical form. Both are kept, as in the catalog.
4. **Settled (DEC-291): 8-digit input (R3).** The field is 9 positions, and 8-digit values are padded with `0` on the left. `isValid`, `format` and `parse` accept the 8 digits. The source speaks of stored values, not of input: this is a call, not a Tier 1 reading.
