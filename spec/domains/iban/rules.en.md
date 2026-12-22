# Brazilian IBAN (`iban`)

> Catalog (generated, do not edit): family `payments` · `iban.format` (official, read, no contract yet), `iban.getInfo` (consensus, cited, no contract yet), `iban.isValid` (consensus, cited, no contract yet), `iban.parse` (official, read, no contract yet)

> The PT-BR text is normative (C-DOC-1). This text must carry the same rule ids as `rules.pt-br.md`.

## What it is

The Brazilian IBAN is the bank account identifier for international transfers. The banking associations set the format by consensus and the BCB registered it (Circular 3.625, of 14/02/2013). The code has 29 characters: `BR`, two check digits, the bank's ISPB (8), the branch (5), the account with its own check digit (10), the account type (1) and the holder (1). The BCB requires a fixed length and upper-case letters.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `bcb-iban-guideline` | Implementation guidelines for the IBAN in Brazil, BCB Circular 3.625 (14/02/2013) | 1 | p. 2 (Formation of the IBAN, number of characters); p. 3 (supplementary requirements: upper case, fixed length, printed format) | read | Read from the archived text. It gives the layout, the fixed length, the range 02 to 98 and the reference to mod 97. It gives neither the calculation steps nor the letter values: those come from ISO 13616, which is not archived. It does not define the order of holders 3 to 9 or the account type dictionary |

What the source **does not** settle: the check-digit steps (ISO 13616 and ISO 7064, cited by the BCB and not read). So rule R4 is `consensus` and `cited`. The SWIFT participant registry that the BCB links could not be read: the request with curl returned HTTP 403.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `iban.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `iban.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `iban.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `iban.getInfo` | inspect | `(value: string) -> IbanInfo` | none | `invalid_input`, `invalid_check_digit` |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4, C-NORM-5 and C-NORM-7 apply.
- Separators (C-NORM-3): the ASCII space, at any position. The dot and the hyphen are invalid characters. Printing in groups uses a space (p. 3).
- Case (C-NORM-5): ASCII letters `a`-`z` become upper case before any other rule. The BCB asks that validators do not refuse a value because of case (p. 3).
- Alphabet by position: 1 and 2, letters `A`-`Z` (`BR`); 3 and 4, digits; 5 to 27, digits; 28, one ASCII alphanumeric character (DEC-107); 29, one ASCII alphanumeric character (DEC-108).
- Length: exactly 29 characters after normalisation.
- Canonical form: 29 characters, no space: `BR1800360305000010009795493C1`.
- Display mask: groups of four characters separated by a space, the last group having one character: `BR18 0036 0305 0000 1000 9795 493C 1` (p. 3).

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `iban.R1` | After normalisation, the value has 29 characters | all | `bcb-iban-guideline` (p. 2, "Quantidade total de caracteres: 29"; p. 3, fixed length) | official | read |
| `iban.R2` | Positions 1 and 2 are `BR`, the country code under ISO 3166-1 | all | `bcb-iban-guideline` (p. 2) | official | read |
| `iban.R3` | Positions 3 and 4 are check digits. The value must be between 02 and 98. The values 00 and 01 are invalid, whatever the rest | isValid, getInfo | `bcb-iban-guideline` (p. 2, "faixa de 02 a 98") | official | read |
| `iban.R4` | The check-digit pair holds when the number, with `BR` and the two digits moved to the end and each letter replaced by its two-digit value (A = 10 to Z = 35), leaves remainder 1 when divided by 97. To calculate the pair: DV = 98 − (N mod 97), where N is positions 5 to 29 followed by `1127` (B = 11, R = 27) and `00` | isValid, getInfo | `bcb-iban-guideline` (p. 2, "mod 97 conforme norma ISO 7064"). The steps and the letter values come from ISO 13616, not archived | consensus | cited |
| `iban.R5` | Positions 5 to 12: ISPB, 8 ASCII digits. The value is not checked against the STR participant list (DEC-109) | all | `bcb-iban-guideline` (p. 2, ISPB) | official | read |
| `iban.R6` | Positions 13 to 17: branch, 5 ASCII digits, no check digit | all | `bcb-iban-guideline` (p. 2) | official | read |
| `iban.R7` | Positions 18 to 27: account number, 10 ASCII digits, including the account's own check digit. That digit has no rule in the sources and is not checked | all | `bcb-iban-guideline` (p. 2) | official | read |
| `iban.R8` | Position 28: account type, one ASCII alphanumeric character (DEC-107) | all | `bcb-iban-guideline` (p. 2, "1 caractere alfanumérico ... tipo conta"; format `a1`) | official | read |
| `iban.R9` | Position 29: holder, one ASCII alphanumeric character. The holder order (1 for the first, 2 for the second, A to Z from the tenth) is not checked (DEC-108) | all | `bcb-iban-guideline` (p. 2, note on the holders) | official | read |
| `iban.R10` | ASCII letters become upper case before the other rules. Case is never a reason to refuse | all | `bcb-iban-guideline` (p. 3, "Caracteres maiúsculos"); C-NORM-5 | official | read |
| `iban.R11` | `format` returns the 29 characters in groups of four, separated by a space, the last group having one character. It does not check R3 and R4 (C-SIG-2) | format | `bcb-iban-guideline` (p. 3, "Formato impresso"); C-SIG-2 | official | read |
| `iban.R12` | `parse` returns the canonical form of a value that satisfies R1, R2 and R5 to R10. It does not check R3 and R4 (C-SIG-2) | parse | C-NORM-6, C-SIG-2 | convention | n/a |
| `iban.R13` | `getInfo` returns the ISPB, branch, account, type and holder of the value. If R1, R2 or R5 to R10 fail, `invalid_input`. If R3 or R4 fail, `invalid_check_digit` (C-ERR-1, C-SIG-6) | getInfo | C-ERR-1, C-SIG-6 | convention | n/a |

## Edge cases

- `""` and `"   "`: `isValid` false; `format` and `parse` give `invalid_input` (R1). Convention.
- `"BR18 0036 0305 0000 1000 9795 493C 1"` (with spaces): valid. Same as the canonical form (R1, R10).
- `"br1800360305000010009795493c1"` (lower case): valid. Case is normalised (R10).
- `"BR1800360305000010009795493"` (27 characters): invalid (R1).
- `"BR1800360305000010009795493C10"` (30 characters): invalid (R1). No truncation.
- `"PT1800360305000010009795493C1"`: country other than `BR`. Invalid (R2).
- `"BR9800360305000010009795493C1"`: wrong check digits. `isValid` false (R4). `format` returns the grouped form (R11).
- `"BR0000360305000010009795493C1"` and `"BR0100360305000010009795493C1"`: check digits 00 and 01 are outside the range. Invalid (R3), even if the rest of the value is right.
- `"BR1800360305000010009795493C1"` with one digit changed in the branch: the remainder changes and R4 fails. Convention: mod 97 detects any single-digit error.
- Account type `"c"` (lower case): becomes `C` (R10). Valid if the remainder holds.
- Holder `"0"`: accepted by R9 (alphanumeric). The order is not checked (DEC-108).
- A value of more than 256 characters: `isValid` false without further work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `BR1800360305000010009795493C1` | isValid | true | R1 to R10 | derived | computed with R4 (ISPB 00360305, CAIXA ECONOMICA FEDERAL, in the STR list) |
| `BR9200000000000010000000001C1` | isValid | true | R1 to R10 | derived | computed with R4 (ISPB 00000000, BCO DO BRASIL S.A.; branch 00001; account 0000000001; type C; holder 1) |
| `BR9800360305000010009795493C1` | isValid | false | R4 | derived | the right pair is `18` |
| `BR1800360305000010009795493C1` | format | `BR18 0036 0305 0000 1000 9795 493C 1` | R11 | official | `bcb-iban-guideline` (p. 3, groups of four) |
| `br18 0036 0305 0000 1000 9795 493c 1` | parse | `BR1800360305000010009795493C1` | R10, R12 | derived | C-NORM-5 |
| `BR1800360305000010009795493` | isValid | false | R1 | derived | 27 characters |
| `BR9200000000000010000000001C1` | getInfo | ISPB `00000000`, branch `00001`, account `0000000001`, type `C`, holder `1` | R13 | derived | components from R5 to R9 |
| `BR9800360305000010009795493C1` | getInfo | `invalid_check_digit` | R13 | derived | R4 fails |
| `PT1800360305000010009795493C1` | getInfo | `invalid_input` | R13, R2 | derived | country other than BR |

Round-trip properties (C-SIG-3): for every `x` where `parse(x)` succeeds, `parse(format(x)) == parse(x)` and `isValid(format(x)) == isValid(x)`.

## Open points

1. **Check-digit algorithm** (R4). The source we read says "mod 97 per ISO 7064" and the range 02 to 98, but not the steps or the letters. The rule stays `consensus`, `cited`, until ISO 13616 or the SWIFT registry is read. The registry returned HTTP 403 to curl and was not reached another way. Pietro or Brave can fetch the text.
2. **Account type** (DEC-107). The format says `a1` (one letter) and the text says "alphanumeric". The type dictionary of the Catálogo de Mensagens e de Arquivos do SFN is not archived. The recommendation is to accept one letter or digit.
3. **Holders 3 to 9** (DEC-108). The text defines the first, the second and the tenth onwards. Holders 3 to 9 do not appear. The recommendation is to accept any alphanumeric character and not check the order.
4. **ISPB against the STR list** (DEC-109). The text says the ISPB comes from the STR list, but does not say validators must check the list. The recommendation is not to check it. Callers who need the bank name use `bank.getByIspb`.
5. **Account check digit** (positions 18 to 27). The text says the field has a check digit but not the algorithm. It is not checked (R7).
6. **Version.** The circular dates from 2013. Later BCB rules on the IBAN have not been checked.
