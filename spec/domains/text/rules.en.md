# Text helpers (`text`)

> Catalog (generated, do not edit): family `words-and-text` · `text.capitalize` (pending), `text.removeAccents` (pending)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

Two helpers for text that a person reads or types. `capitalize` makes the first letter upper case. `removeAccents` takes the accents off Portuguese letters. Neither one checks the text or refuses it. No law, act or standard sets what they must return, so every rule here is a convention of this spec: the accent and case table of C-NORM-10 (DEC-77), and the meaning of `capitalize` (DEC-136).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `unicode-uax15` | Unicode Standard Annex #15, Unicode Normalization Forms, revision 58 (Unicode 18.0.0, 2026-08-12) | 2 | §1.2 | read | Archived in `spec/evidence/unicode-uax15.txt`. Not a rule source here: C-NORM-10 says no Unicode normalisation is applied, so a decomposed letter does not fold. Kept as the reference for what NFD does. |

No source sets the meaning of `capitalize`, or the list of accented letters. Both come from this spec (C-NORM-10, DEC-77, DEC-136).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `text.capitalize` | convert · **pending** | `(value: string) -> string` | none | none (an empty value returns an empty string) |
| `text.removeAccents` | convert · **pending** | `(value: string) -> string` | none | none (an empty value returns an empty string) |

## Normalisation

No C-NORM rule applies to the input: these helpers do not trim, do not cap the length (C-NORM-8 is for identifiers), and do not check the alphabet. The accent and case table is C-NORM-10. Every code point outside the table is returned as it came in.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `text.R1` | `capitalize` maps the first code point to upper case, using the C-NORM-10 case pairs (ASCII `a`-`z` and the letter pairs of the table). Every other code point is returned unchanged, including the rest of the value | capitalize | C-NORM-10 (DEC-77) for the pairs; DEC-136 for the choice to change only the first letter | convention | - |
| `text.R2` | `capitalize` uses the simple, locale-free mapping of C-NORM-10. No Turkish rule: `i` becomes `I` and dotless `ı` is not in the pairs | capitalize | C-NORM-10 (DEC-77) | convention | - |
| `text.R3` | `removeAccents` folds the letters of the C-NORM-10 table to their base letter: `á à â ã ä` to `a`, `ç` to `c`, `é ê` to `e`, `í` to `i`, `ó ô õ` to `o`, `ú ü` to `u`, and the same in upper case. Nothing else folds | removeAccents | C-NORM-10 (DEC-77) | convention | - |
| `text.R4` | No Unicode normalisation is done. A base letter followed by a combining mark (for example `a` and U+0301) does not fold, and the mark stays. A letter outside the table stays, for example `ß`, `ø`, `đ`, `æ`, `ñ`, `è` | removeAccents, capitalize | C-NORM-10 (DEC-77) | convention | - |
| `text.R5` | Neither function raises an error for any string. An empty value returns an empty string | capitalize, removeAccents | C-SIG-1 (no check on the value) | convention | - |

Worked example: `removeAccents("ação")` gives `"acao"` (R3). `capitalize("josé da silva")` gives `"José da silva"` (R1): only the first letter changes, so `capitalize` does not make a title.

## Edge cases

- `""`: both return `""` (R5).
- `"ßa"`: `capitalize` returns `"ßa"`, because `ß` is not in the pairs (R1).
- `"ação"` written with a combining acute after the `a` (decomposed): `removeAccents` returns the decomposed text unchanged (R4).
- `"ñ"` and `"è"`: not in the table, so unchanged (R4). Neither letter is used in Brazilian Portuguese.
- `"ı"` (dotless i): not in the pairs, unchanged (R2).
- `"  ação"` (leading spaces): `capitalize` changes nothing at the start, because a space has no case (R1). No trim is done.
- A value of any length: both functions handle it. No length rule applies (R5).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `"ação"` | removeAccents | `"acao"` | R3 | convention | C-NORM-10 table |
| `"São Paulo"` | removeAccents | `"Sao Paulo"` | R3 | convention | C-NORM-10 table |
| `"Ç"` | removeAccents | `"C"` | R3 | convention | C-NORM-10 table |
| `"ø"` | removeAccents | `"ø"` | R4 | convention | C-NORM-10 (not in the table) |
| `"ação"` | capitalize | `"Ação"` | R1 | convention | R1 |
| `"josé da silva"` | capitalize | `"José da silva"` | R1 | convention | R1 |
| `"ßa"` | capitalize | `"ßa"` | R1 | convention | R1 |
| `""` | capitalize | `""` | R5 | convention | R5 |

Properties (C-SIG-3): `removeAccents(removeAccents(x)) == removeAccents(x)`. `capitalize(capitalize(x)) == capitalize(x)`.

## Open points

1. **Meaning of `capitalize` (DEC-136).** The chosen meaning is "first letter upper case, rest unchanged". The other common meaning, "first letter upper case, rest lower case", would change names such as `"McDonald"`. Open: confirm the choice.
2. **Letters outside the table (C-NORM-10).** `è`, `ì`, `ò`, `ù`, `ñ` do not fold. They are not Portuguese letters. Open: whether the table should grow. A change would be a new DEC.
3. **No source for either helper: pending.** Both stay pending. `spec/tools/catalog.py` (`written_errors`) accepts a written function only with an `official` or `consensus` rule, and these helpers have convention rules only. `conventions.md` (provenance `none`) says text helpers carry `none`. Open: let the checker accept `none` for helpers, or label them `consensus` (DEC-60). Decide before they are written.
