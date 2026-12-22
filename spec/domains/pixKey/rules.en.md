# Pix key (`pixKey`)

> Catalog (generated, do not edit): family `payments` · `pixKey.getInfo` (consensus, read, no contract yet), `pixKey.isValid` (consensus, read, no contract yet)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

A Pix key is the identifier that the DICT (the national directory of Pix keys, run by the BCB) stores for a payment account. A key is one of five types: a mobile phone number, an e-mail address, a CPF, a CNPJ, or a random key (EVP, a UUID that the DICT generates). This document covers only the format of a key, so that `isValid` can tell a well-formed key from a malformed one. It does not check whether the key is registered in the DICT, or whether it belongs to the person who gives it (open point 4).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `bcb-manual-dict` | Manual Operacional do DICT v8.5 (IN BCB 766/2026) | 1 | Section "Chaves Pix", table of key formats; note 2 (random key) | read | Archived text (`spec/evidence/bcb-manual-dict.txt`). Gives: phone in E.164 (`+XXXXXXXXXXXXX`); e-mail `xxxxxxxx@xxxxxxx.xxx(.xx)`, at most 77 characters, validated by a regular expression of the DICT API specification (not archived); CPF with 11 digits, no dots or dashes; CNPJ alphanumeric, 14 characters, no dots or dashes; random key as a UUID per RFC 4122. The regular expressions are not in the manual text we read. |
| `bcb-manual-iniciacao-pix` | Manual de Padrões para Iniciação do Pix v2.11.0 | 1 | - | read | Read. No rule here cites it. The DICT manual above is the source for the key formats. |
| `dr-a15` | Secondary research compilation (Dec 2026), A15 Pix | 2 | Section A15 | read | Gives the regular expressions for phone (`^\+55[1-9]{2}9\d{8}$`), CNPJ (`^[0-9A-Z]{12}\d{2}$`) and random key (`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`), and the e-mail rule of 77 characters. Those expressions are the compilation's own; the DICT API text they come from was not read. Checked for internal consistency, not as an authority. |

What the sources do **not** settle: the e-mail regular expression (R3, open point 1), the case and version bits of the random key (open point 2), and whether a key is registered (open point 4).

Cross-domain rules used: the CPF rules of `cpf` (R1-R5) and the CNPJ check digits of `cnpj` (R5, R6). A phone DDD is checked against the 67 codes of `areaCode` (R1).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `pixKey.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `pixKey.getInfo` | inspect | `(value: string) -> record<PixKeyInfo>`, where `PixKeyInfo = { type: string }` (`"phone"`, `"email"`, `"cpf"`, `"cnpj"` or `"random"`; names are ours) | none | `invalid_input` (the value is not a valid key, R9) |

## Normalisation

- Trim only (C-NORM-2). No other character is removed or changed: the DICT stores keys without separators (R4, R5), and the case rule of R5 and R6 is exact.
- Alphabet: depends on the type (R2-R6). ASCII only.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `pixKey.R1` | The key is first trimmed (C-NORM-2). Then it must match the format of exactly one type (R2-R6). The type is read from the shape: a `+` at the start is a phone; an `@` is an e-mail; 11 digits are a CPF; 14 characters `0-9` and `A-Z` are a CNPJ; 36 characters with hyphens at positions 9, 14, 19 and 24 are a random key. Any other value is invalid | all | `bcb-manual-dict` (key table: one format per type); C-NORM-2 | official | read |
| `pixKey.R2` | Phone: `+55`, a DDD, then `9` and 8 digits: `^\+55[1-9]{2}9\d{8}$`. The DDD must be one of the 67 codes of `areaCode` (R1), the strict mode of DEC-65 | isValid, getInfo | `bcb-manual-dict` (E.164, `+XXXXXXXXXXXXX`); `dr-a15` (regular expression); `areaCode` R1 (DDD list) | consensus | read |
| `pixKey.R3` | E-mail: at most 77 characters in all, in the shape `xxxxxxxx@xxxxxxx.xxx(.xx)` of the DICT manual. The regular expression of the DICT API is open point 1 | isValid, getInfo | `bcb-manual-dict` (e-mail row: the shape and the 77-character maximum) | official | read |
| `pixKey.R4` | CPF: exactly 11 digits, with no dots or dashes. The digits must pass the CPF rules of `cpf` (R3 to R5: check digits and no all-same value) | isValid, getInfo | `bcb-manual-dict` (CPF, 11 digits, no separators); `dr-a15` (`^\d{11}$` and valid DV); `cpf` R3-R5 | consensus | read |
| `pixKey.R5` | CNPJ: exactly 14 characters from `0`-`9` and `A`-`Z`, with no dots, slashes or dashes. Lower-case letters are not accepted. The check digits must pass the `cnpj` rules (R5, R6, with the ASCII value minus 48 of R4) | isValid, getInfo | `bcb-manual-dict` (CNPJ, 14 characters alphanumeric, no separators); `dr-a15` (`^[0-9A-Z]{12}\d{2}$`); `cnpj` R4-R6; C-NORM-5 (case) | consensus | read |
| `pixKey.R6` | Random key: 36 characters in the form `8-4-4-4-12` hexadecimal, lower case (`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`). Version and variant bits are not checked (open point 2) | isValid, getInfo | `bcb-manual-dict` (UUID per RFC 4122); `dr-a15` (regular expression) | consensus | read |
| `pixKey.R7` | `isValid` returns `true` if and only if the value passes R1 and the rule of its type (R2-R6; for an e-mail, R3 and R9). It never raises an error because of the value (C-SIG-1). It does not check registration in the DICT (open point 4) | isValid | C-SIG-1; R1-R6, R9; DEC-60 (partial hold: the DICT validity rule) | convention | - |
| `pixKey.R8` | `getInfo` returns `{ type }` for a value that `isValid` accepts. For any other value it raises `invalid_input` (C-SIG-6) | getInfo | C-SIG-6; C-ERR-1 | convention | - |
| `pixKey.R9` | E-mail: exactly one `@`, with at least one character on each side. This is our reading of the shape, which the manual does not print | isValid, getInfo | R3; C-PROV-1 (convention) | convention | - |

## Edge cases

- `""` and `"   "`: `isValid` gives `false`; `getInfo` raises `invalid_input` (R1). Convention.
- `"+5511987654321"` (phone, DDD 11, `9` then 8 digits): valid (R2). `"+5511 98765-4321"` (with separators): invalid (R2). No separator is removed.
- `"+5510998765432"` (DDD 10): invalid (R2, DDD not in the 67 codes). This is the test vector of `dr-a15`, which uses a DDD that does not exist.
- `"pix@bcb.gov.br"`: valid (R3). `"Pix@bcb.gov.br"`: passes R3 as written; whether upper case is allowed is open point 1.
- `"52998224725"` (CPF with a valid DV): valid (R4). `"529.982.247-25"`: invalid (R4, no separators).
- `"11111111111"` (11 equal digits): invalid (R4, the CPF rule R5).
- `"12ABC34501DE35"` (CNPJ with letters, valid DV): valid (R5). `"12abc34501de35"` (lower case): invalid (R5). `"12.ABC.345/01DE-35"`: invalid (R5).
- `"123e4567-e89b-12d3-a456-426655440000"` (lower-case UUID): valid (R6). `"123E4567-E89B-12D3-A456-426655440000"` (upper case): invalid (R6). Open point 2.
- A value over 256 characters: `isValid` gives `false` (C-NORM-8).
- A value that could be two types: `+a@b.co` has a `+` at the start and an `@`. R1 reads the `+` first, so it is a phone and fails R2 (invalid). No other two shapes overlap: CPF, CNPJ and random keys have no `+` and no `@`, and their lengths differ.

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `+5511987654321` | isValid | true | R1, R2, R7 | derived | DDD 11 is in the 67 codes |
| `+5510998765432` | isValid | false | R2, R7 | secondary | `dr-a15` vector; DDD 10 does not exist |
| `pix@bcb.gov.br` | isValid | true | R1, R3, R7 | secondary | `dr-a15` example |
| `123e4567-e89b-12d3-a456-426655440000` | isValid | true | R1, R6, R7 | secondary | `dr-a15` example |
| `52998224725` | isValid | true | R1, R4, R7 | derived | `cpf` example, valid DV |
| `11111111111` | isValid | false | R4 | derived | all-same digits (`cpf` R5) |
| `12ABC34501DE35` | isValid | true | R1, R5, R7 | secondary | `cnpj` example with a valid alphanumeric DV |
| `12ABC34501DE36` | isValid | false | R5 | derived | DV wrong |
| `52998224725` | getInfo | `{ type: "cpf" }` | R1, R4, R8 | derived | type from shape |
| `pix@` | getInfo | error `invalid_input` | R3, R8 | derived | no domain after `@` |

## Open points

1. **E-mail regular expression.** The DICT manual says the e-mail is validated by the regular expression of the DICT API specification. That specification was not read, so R3 checks only the `@`, the length, and the non-empty parts. Open: read the DICT API specification, or accept R3 as it is. Upper case is not decided either.
2. **Random key: case and version bits.** The manual says UUID per RFC 4122. `dr-a15` gives a lower-case regular expression without checking the version nibble. Open: is the key stored lower case, and must the version and variant bits be checked?
3. **Phone regular expression.** `dr-a15` gives `9` after the DDD, which is the mobile form. The manual says E.164, and the DDD list follows `areaCode`. Open: confirm the `9` rule with the DICT API text.
4. **Registration and ownership not checked.** The DICT rule on a key's validity (registration, status, holder) is on partial hold (DEC-60). `isValid` checks the format only. A key that passes is not thereby registered.
5. **Strict DDD (DEC-65).** Phone DDDs are checked against the 67 codes, as in `phone`. This is the strict reading. The permissive reading (any `[1-9]{2}`) is not used.
6. **Field name of `getInfo`.** `type` and its values are this library's names. The sources give the types in words only.
