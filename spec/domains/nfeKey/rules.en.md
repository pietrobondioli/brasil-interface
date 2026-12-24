# NF-e access key (`nfeKey`)

> Catalog (generated, do not edit): family `fiscal-keys` · `nfeKey.format` (official, read), `nfeKey.getInfo` (official, read), `nfeKey.isValid` (official, read), `nfeKey.parse` (official, read)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The access key (chave de acesso) identifies one fiscal electronic document: NF-e, NFC-e and the other documents that the ENCAT authorisation environments share (CT-e, MDF-e and others). It has 44 characters: a 43-character body and one check digit. From July 2026 the 12 first characters of the issuer CNPJ may be letters (the alphanumeric CNPJ, NT Conjunta 2025.001). The two check digits of the CNPJ stay numeric. A CPF issuer is still allowed in these positions. The check digit of the key is always numeric.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `nfe-ntcj-2025-001` | Nota Técnica Conjunta 2025.001 (CNPJ alfanumérico em DF-e), version 1.00, 25 April 2025 | 1 | §4 (CNPJ fields), §5 (key layout and check digit), Anexo I (CNPJ check, JavaScript), Anexo II (key check, VB.NET) | read | Full body read on the archived PDF text (`nfe-ntcj-2025-001.txt`). Its §4 regex and §5 regex are the alphabet rule. The letters I, O, U, Q and F are asked to be excluded, and the note says this is not yet confirmed (open point 1) |
| `nfe-nt-2025-002` | NT 2025.002-RTC (NF-e / NFC-e adjustments, tax reform) | 1 | §5 "Padrões" and validation rules BB05-60 to BB05-160 (`refDFeAnt`) | cited | Read only at the BB05 rules, by search. The archived copy is version 1.51 (July 2026), while the title in `sources.json` and `dr-a16` says 1.61. Its key rules apply only to a referenced key in a government purchase, and are not adopted here (open point 2) |
| `dr-a16` | Secondary research compilation (Dec 2026), section A16 (NF-e and NFS-e keys) | 2 | Section A16 | read | Used as a cross-check of the examples. Its NFS-e example is wrong and is not used (see `nfseKey`). Tier 2 consensus. Checked for internal consistency, not as an authority |

What the sources settle: the 44-field layout, the alphabet by position, and the Módulo 11 check digit are all in the NT Conjunta, which we read. Nothing in this doc rests on the secondary compilation alone.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `nfeKey.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `nfeKey.format` | format | `(value: string) -> string` | none | `invalid_input` |
| `nfeKey.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `nfeKey.getInfo` | inspect | `(value: string) -> record<NfeKeyInfo>` where `NfeKeyInfo = { uf: string, yearMonth: string, issuer: string, model: string, series: string, number: string, emissionType: string, numericCode: string, checkDigit: string }` | none | `invalid_input`, `invalid_check_digit` |

## Normalisation

- C-NORM-1, C-NORM-4, C-NORM-5, C-NORM-6 and C-NORM-7 apply.
- Separators (C-NORM-3): ASCII space only.
- Case (C-NORM-5): ASCII `a`-`z` fold to `A`-`Z` in one step. Letters are allowed only in positions 7 to 18 (R4).
- Length: exactly 44 after normalisation. No padding.
- Canonical form: 44 characters, upper case, no spaces, for example `35260747300005000101550010000000011000000013`.
- Display mask: groups of four characters separated by one space, for example `3526 0747 3000 0500 0101 5500 1000 0000 0110 0000 0013`.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `nfeKey.R1` | After normalisation the value is exactly 44 characters | all | `nfe-ntcj-2025-001` §5 (44 posições); C-NORM-7 | official | read |
| `nfeKey.R2` | The only separator is the ASCII space. Any other character makes the value invalid | all | C-NORM-3, C-NORM-4 | convention | n/a |
| `nfeKey.R3` | ASCII letters fold to upper case before any other check | all | C-NORM-5 | convention | n/a |
| `nfeKey.R4` | Positions 1-6 and 19-44 are ASCII digits. Positions 7-18 (the first 12 characters of the issuer CNPJ, without its 2 check digits) are ASCII `A`-`Z` or `0`-`9`. Layout regex `[0-9]{6}[A-Z0-9]{12}[0-9]{26}` | all | `nfe-ntcj-2025-001` §4 (CNPJ regex `[A-Z0-9]{12}[0-9]{2}`) and §5 (key regex) | official | read |
| `nfeKey.R5` | Check digit: take positions 1-43; map each character to its ASCII code minus 48 (`0`-`9` give 0-9, `A` gives 17, `B` 18, and so on); multiply from the rightmost position by weights 2, 3, … 9, then 2 again; s = Σ; r = s mod 11; dv = 0 if r < 2, else 11 − r. Position 44 must equal dv | isValid, getInfo | `nfe-ntcj-2025-001` §5 "Cálculo do DV da Chave de Acesso"; Anexo II | official | read |
| `nfeKey.R6` | Fields by position: uf 1-2 (cUF); yearMonth 3-6 (AAMM); issuer 7-20 (CNPJ, or a CPF in some documents); model 21-22; series 23-25; number 26-34; emissionType 35; numericCode 36-43; checkDigit 44 | getInfo | `nfe-ntcj-2025-001` §5 (table of the 44 fields) | official | read |
| `nfeKey.R7` | `yearMonth` reads AAMM as year `20AA` and month `MM`, so `2607` gives `2026-07` | getInfo | convention (BB05-90 compares the two digits with 06 and the current year, `nfe-nt-2025-002`) | convention | n/a |
| `nfeKey.R8` | `format` groups the 44 characters in fours, separated by one space | format | convention (display) | convention | n/a |
| `nfeKey.R9` | `parse` returns the canonical form of a value that satisfies R1 to R4 | parse | C-NORM-6 | convention | n/a |

Remainder map for R5 (no default is assumed):

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dv | 0 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

Worked example (`35260747300005000101550010000000011000000013`, a made-up key; Anexo II of the NT gives the algorithm but no example key):

- Positions 1-43 are the first 43 characters. Weights from the right are 2, 3, 4, 5, 6, 7, 8, 9, 2, … The sum is s = 338. r = 338 mod 11 = 8. dv = 11 − 8 = 3. Position 44 is `3`: valid.

Worked example with an alphanumeric CNPJ (`35260712ABC34501DE35550010000000011100000008`, issuer `12ABC34501DE35`): letters count as ASCII code minus 48, so `A` = 17, `B` = 18, `C` = 19. The first 43 characters give s = 696. r = 696 mod 11 = 3, dv = 11 − 3 = 8. Position 44 is `8`: valid.

## Edge cases

- `""` and `"   "`: `isValid` false; `format`, `parse` and `getInfo` raise `invalid_input` (R1). Convention.
- `"3526 0747 3000 0500 0101 5500 1000 0000 0110 0000 0013"` (with spaces): valid. It normalises to the 44-character form (R2, R5).
- `"3526074730000500010155001000000001100000001"` (43 characters): invalid (R1).
- `"35260747300005000101550010000000011000000014"`: check digit 4, not 3. `isValid` false (R5). `getInfo` raises `invalid_check_digit`.
- `"35260712abc34501de35550010000000011100000008"` (lower-case issuer letters): valid after R3 folds them (R4).
- A letter in a digit position, for example position 1 (`"A5260747300005..."`): invalid (R4). Convention.
- A CPF issuer, `35260700060000000060550010000000011100000309`: valid (R4, R5). The CPF occupies 14 positions with zeros on the left.
- Letters I, O, U, Q and F in positions 7 to 18: accepted by R4, which follows the NT regex. The NT asks for their exclusion, not yet confirmed (open point 1).
- Full-width or Arabic-Indic digits: invalid (C-NORM-4).
- A value longer than 256 characters: `isValid` false without further work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `35260747300005000101550010000000011000000013` | isValid | true | R1, R4, R5 | derived | `nfe-ntcj-2025-001` Anexo II, algorithm only (s = 338, r = 8, dv = 3); made-up key, also in the `dr-a16` copy |
| `35260747300005000101550010000000011000000013` | getInfo | `{uf: "35", yearMonth: "2026-07", issuer: "47300005000101", model: "55", series: "001", number: "000000001", emissionType: "1", numericCode: "00000001", checkDigit: "3"}` | R6, R7 | derived | layout of `nfe-ntcj-2025-001` §5 |
| `35260747300005000101550010000000011000000014` | isValid | false | R5 | derived | expected check digit 3 |
| `35260712ABC34501DE35550010000000011100000008` | isValid | true | R4, R5 | derived | alphanumeric CNPJ root, computed with Anexo I and Anexo II |
| `35260712ABC34501DE35550010000000011100000008` | getInfo | `{uf: "35", yearMonth: "2026-07", issuer: "12ABC34501DE35", model: "55", series: "001", number: "000000001", emissionType: "1", numericCode: "10000000", checkDigit: "8"}` | R4, R6 | derived | layout of `nfe-ntcj-2025-001` §5 |
| `35260700060000000060550010000000011100000309` | isValid | true | R4, R5 | derived | CPF in the issuer positions |
| `3526074730000500010155001000000001100000001` | isValid | false | R1 | convention | 43 characters |
| `35260747300005000101550010000000011000000013` | format | `3526 0747 3000 0500 0101 5500 1000 0000 0110 0000 0013` | R8 | convention | display |
| `3526 0747 3000 0500 0101 5500 1000 0000 0110 0000 0013` | parse | `35260747300005000101550010000000011000000013` | R9 | convention | C-NORM-6 |

Round-trip properties (C-SIG-3): for every `x` with `parse(x)` ok, `parse(format(x)) == parse(x)` and `isValid(format(x)) == isValid(x)`.

## Open points

1. **Letters I, O, U, Q and F (DEC-102).** The NT asks that these letters be excluded from the alphanumeric CNPJ and says the request must be confirmed. The docs follow the NT regex, which accepts `A`-`Z`. Until ENCAT and the Receita confirm, a key with one of these letters is valid here. Pietro or the ENCAT answer decides.
2. **Structural checks of NT 2025.002 (DEC-103).** BB05-80 to BB05-130 give checks for a referenced key: UF code valid, year not before 06 or after the current year, month 01 to 12, CNPJ or CPF digits by series (series 0-909 CNPJ, 910-969 CPF), number not zero. They apply to `refDFeAnt` in a government purchase. Not applied in `isValid` in v1.0. A UF table is also needed, and it is not in the sources yet.
3. **CNPJ check digits in the key.** Positions 19-20 are not checked by `nfeKey` (the `cnpj` domain owns that rule).
4. **Version of NT 2025.002.** The archived copy reads version 1.51, July 2026. The title in `sources.json` and `dr-a16` says 1.61. Which one governs needs confirming before the `nfe-nt-2025-002` source is marked `read`.
5. **Models.** The check is the same for every `mod` value. The docs do not check that `model` is 55, 65 or another value of the ENCAT list (not read).
