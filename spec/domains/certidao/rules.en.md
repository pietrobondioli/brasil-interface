# Certificate: Código Nacional de Matrícula (`certidao`)

> Catalog (generated, do not edit): family `legal-and-registries` · `certidao.format` (official, read), `certidao.getInfo` (consensus, cited), `certidao.isValid` (hold, DEC-60), `certidao.parse` (official, read)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The Código Nacional de Matrícula (CNM) is the single national number of a property registry entry (matrícula) of a real-estate registry office (registro de imóveis). It is printed on each sheet of the entry and on the certificates issued from it. It has 16 digits in four fields, `CCCCCC.L.NNNNNNN-DD`: the registry office code (CNS), the book (2 = Registro Geral, 3 = Registro Auxiliar), the order number of the entry, and two check digits. This document covers only this CNM. The notarial matrícula (24 digits) and the protocol number (NNP) are other identifiers and are not covered (open point 3).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `cnj-provimento-certidoes` | CNJ, Código Nacional de Normas da Corregedoria Nacional, Foro Extrajudicial (CNN/CN/CNJ-Extra), Provimento 149/2023, as amended (text marked "Alterado") | 1 | Arts. 330 (CNM structure, §§ 1 and 2), 331-333 (insertion, reuse, PGV-CNM) | read | The archived text is the consolidated code with the amendments up to Provimento 242 of 21/07/2026. Art. 330 gives the structure, the field sizes, the book digits and the check digits (`Módulo 97 Base 10, conforme Norma ISO 7064:2003`). It does not write the formula out. |
| `iso-7064` | ISO 7064:2003, MOD 97-10 | 2 | MOD 97-10 check digits | cited | Named by art. 330 §2 for the check digits. Not read. The formula in R4 is the standard one, but it is not checked against the ISO text. |
| `lei-6015-1973` | Lei 6.015/1973, art. 235-A and art. 176 §1 item 1 | 1 | Art. 235-A (CNM); art. 176 (order number) | cited | Cited by art. 330. Not read, and not in `spec/evidence`. |

What the sources do **not** settle: the formula of the check digits in words (R4 rests on the ISO name), whether the code must match a live entry (the validation service PGV-CNM of art. 333 is online and out of this library), and which CNJ act is in force for the older Provimentos (open point 2).

Wrong citations, do not re-add: none. The catalog note said no check-digit text was found. Art. 330 §2 names the algorithm, so that note is out of date (see DEC-2 in `spec/DECISIONS.md`).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `certidao.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `certidao.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `certidao.getInfo` | inspect | `(value: string) -> record<CertidaoInfo>`, where `CertidaoInfo = { cns: string, book: string, number: string, checkDigits: string }` (field names are ours) | none | `invalid_input` (shape); `invalid_check_digit` (R4) |
| `certidao.isValid` | predicate · **hold** | not written (DEC-2) | - | - |

## Normalisation

- Trim (C-NORM-2). Then the value is either the 16 digits in a row, or the masked form `CCCCCC.L.NNNNNNN-DD` with the separators in those positions only (R2).
- Alphabet: ASCII digits `0`-`9` (C-NORM-4). No letters.
- Length: exactly 16 digits after normalisation (R1). No padding (C-NORM-7).
- Canonical form: 16 digits, `1234562000000188`.
- Display mask: `CCCCCC.L.NNNNNNN-DD` (R6).

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `certidao.R1` | After normalisation the value has 16 ASCII digits in four fields: CCCCCC (6), L (1), NNNNNNN (7), DD (2) | all | `cnj-provimento-certidoes` art. 330 (caput, "16 (dezesseis) dígitos, em quatro campos") | official | read |
| `certidao.R2` | The masked form has `.` after the 6th digit, `.` after the 7th, and `-` before the last two digits. Those separators are the only ones accepted, and only in those places. Any other separator, or a separator elsewhere, makes the value invalid (DEC-292) | all | `cnj-provimento-certidoes` art. 330, structure `CCCCCC.L.NNNNNNN-DD`; DEC-292 (exception to C-NORM-3, DEC-155) | official | read |
| `certidao.R3` | L (the book) is `2` (Livro 2, Registro Geral) or `3` (Livro 3, Registro Auxiliar). Any other digit makes the value invalid | all | `cnj-provimento-certidoes` art. 330, II | official | read |
| `certidao.R4` | Check digits DD = 98 − ((N × 100) mod 97), where N is the 14-digit number CCCCCC L NNNNNNN as an integer. The result is 02 to 98, two digits. DD is exactly that value: 01 is invalid, even when the 16-digit number leaves remainder 1 mod 97 (DEC-293) | isValid (hold), getInfo | `cnj-provimento-certidoes` art. 330 §2 (names "Módulo 97 Base 10, conforme Norma ISO 7064:2003"); the formula is the standard MOD 97-10 of `iso-7064`, not read | consensus | cited |
| `certidao.R5` | NNNNNNN is exactly 7 digits. A shorter number is not padded by `format`, `parse` or `getInfo` (C-NORM-7). The padding of art. 330 §1 is for building the code from the entry number, not for reading it | format, parse, getInfo | `cnj-provimento-certidoes` art. 330 §1; C-NORM-7 | official | read |
| `certidao.R6` | `format` returns `CCCCCC.L.NNNNNNN-DD` for a value that meets R1, R2 and R3. It does not check R4 (C-SIG-2). Any other value raises `invalid_input` | format | `cnj-provimento-certidoes` art. 330; C-SIG-2; C-SIG-4 | official | read |
| `certidao.R7` | `parse` returns the 16 digits without mask for a value that meets R1, R2 and R3. It does not check R4 (C-SIG-2). Any other value raises `invalid_input` | parse | C-SIG-2; C-SIG-4 | convention | - |
| `certidao.R8` | `getInfo` returns `{ cns, book, number, checkDigits }` as text, the four fields of R1. It needs a value that meets R1-R4 (C-SIG-6). A value that fails R1-R3 raises `invalid_input`; one that fails R4 raises `invalid_check_digit` | getInfo | `cnj-provimento-certidoes` art. 330; C-SIG-6; C-ERR-1 | convention | - |
| `certidao.R9` | A CNM that passes R1-R4 is not checked against any registry entry. Whether the entry exists, is active, or belongs to the certificate is not a question for this library (PGV-CNM, art. 333, is online) | all | `cnj-provimento-certidoes` art. 333 (PGV-CNM, online service) | convention | - |

Worked example (R4), CNM with CNS `123456`, book `2`, number `0000001`:

- The 14-digit number N is `12345620000001`.
- N × 100 = 1234562000000100. Its remainder mod 97 is 10.
- DD = 98 − 10 = 88. The full code is `123456.2.0000001-88`.
- Check: 1234562000000188 mod 97 = 1, as the standard requires.

## Edge cases

- `""` and `"   "`: `format`, `parse` and `getInfo` raise `invalid_input` (R1). Convention.
- `"1234562000000188"` (no mask): valid shape. `parse` returns it. `format` returns `123456.2.0000001-88`.
- `"123456.2.0000001-88"` (masked): valid shape (R2). Same result as the bare form.
- `"123456.2.000001-88"` (6-digit number): invalid (R1, R5). No padding (C-NORM-7).
- `"123456.4.0000001-88"` (book 4): invalid (R3).
- `"123456.2.0000001-87"`: shape valid; `getInfo` raises `invalid_check_digit` (R4).
- `"970000.2.0000042-01"`: `getInfo` raises `invalid_check_digit` (R4). The remainder is 0, and the formula gives 98, not 01 (DEC-293). `"970000.2.0000042-98"` is valid.
- `"123456/2/0000001-88"` or `"123456.2.0000001 88"`: invalid (R2). Convention.
- Letters, or full-width digits: invalid (R1, C-NORM-4).
- A value over 256 characters: `format`, `parse` and `getInfo` raise `invalid_input` (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `123456.2.0000001-88` | getInfo | `{ cns: "123456", book: "2", number: "0000001", checkDigits: "88" }` | R1-R4, R8 | derived | worked example (R4) |
| `1234562000000188` | parse | `1234562000000188` | R1, R7 | derived | bare form |
| `1234562000000188` | format | `123456.2.0000001-88` | R1, R2, R6 | derived | mask of art. 330 |
| `123456.2.0000001-87` | getInfo | error `invalid_check_digit` | R4, R8 | derived | DD must be 88 |
| `123456.4.0000001-88` | format | error `invalid_input` | R3, R6 | derived | book 4 is not 2 or 3 |
| `123456.2.000001-88` | format | error `invalid_input` | R5, R6 | derived | 6-digit number |

The examples are derived from R1-R5 and R8. No CNM from a real entry is used (C-SIG-5).

## Open points

1. **The check-digit formula is `cited`, not `read`.** The ISO 7064 text is not in the evidence. Until it is read (or the ONR specification of PGV-CNM is read), R4 is `consensus` and `cited`, and it cannot be `official`. Once it is read, R4 can move up, and `isValid` can be considered for release from the hold (DEC-2).
2. **Which CNJ act is in force.** The archived text is the consolidated Provimento 149/2023, marked "Alterado". The catalog note also lists Provimentos 2/2009 and 3/2009 for the same matter. Their status is unconfirmed. Until it is settled, this document follows the consolidated text.
3. **Scope.** The Matrícula Notarial Eletrônica (MNE, 24 digits, `CCCCCC.AAAA.MM.DD.NNNNNNNN-DD`, art. 295 §1) and the protocol number (NNP, `AAAAMMDD.NNNNNNNN-VV`, Provimento 242) also use the ISO 7064 Mod 97 check digits. They are not written here.
4. **`isValid` stays on hold (DEC-2).** The brief keeps holds out of this change. With R4 in place, the hold reason ("check-digit text not found") is out of date. The decision to release `isValid` is for a later change.
5. **Field names of `getInfo`.** `cns`, `book`, `number` and `checkDigits` are this library's names. The sources give the fields in words only. Kept (DEC-294).
