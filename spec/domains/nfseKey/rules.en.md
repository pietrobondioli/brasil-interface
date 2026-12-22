# NFS-e access key (`nfseKey`)

> Catalog (generated, do not edit): family `fiscal-keys` · `nfseKey.getInfo` (consensus, cited, no contract yet), `nfseKey.isValid` (consensus, cited, no contract yet), `nfseKey.parse` (consensus, cited, no contract yet)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The access key of a NFS-e (nota fiscal de serviço eletrônica) of the Padrão Nacional has 50 characters. It is the NFS-e identifier (`id`) of 53 positions, without its `NFS` prefix (NT 009/2026 §2.17). The key holds the municipality code, the environment, the issuer's federal identifier (a CPF or a CNPJ, which may be alphanumeric from July 2026), the NFS-e number, the year and month of issue, the series of the DPS (the service declaration the NFS-e is issued from), a random code and one check digit. Since NT 009/2026 v1.02 the random code has 4 characters and may be a letter, and the series of the DPS takes the 5 positions before it.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `nfse-nt-009-2026` | NFS-e Nacional, NT 009/2026 v1.02 (layout update, tax reform) | 1 | §2.1 (CNPJ fields, type C), §2.17 (formation of the `id`, 53 positions) | read | Read in the archived text (`nfse-nt-009-2026.txt`), sections 2.1 and 2.17. The layout of the key comes from here. The text does not state the check-digit algorithm (no Módulo 11 in it) |
| `nfse-nt-008-2026` | NFS-e Nacional, NT 008/2026 v1.02 (DANFSe) | 1 | §2.1.1 (Chave de Acesso, 50 digits), field table "CHAVE DE ACESSO DA NFS-E" | cited | Says the key is the `id` without the `NFS` prefix, 50 positions. Not read in full: cited only for that statement |
| `dr-a16` | Secondary research compilation (Dec 2026), section A16 (NF-e and NFS-e keys) | 2 | Section A16, NFS-e paragraph | read | The check-digit method (Módulo 11, ASCII minus 48, weights 2 to 9 from the right) and one worked example, which the compilation itself flags as wrong. Tier 2 consensus. Checked for internal consistency, not as an authority |

What the sources do **not** settle: the check-digit algorithm of the NFS-e key is not in NT 008 or NT 009. It comes from `dr-a16`, which applies the NF-e method (`nfeKey`). The NFS-e manual that would state it has not been archived. The types of the fields other than the random code and the CNPJ are not in the text we read (open points 2 and 3).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `nfseKey.isValid` | predicate | `(value: string) -> bool` | none | none (returns `false`) |
| `nfseKey.parse` | parse | `(value: string) -> string` | none | `invalid_input` |
| `nfseKey.getInfo` | inspect | `(value: string) -> record<NfseKeyInfo>` where `NfseKeyInfo = { municipalityCode: string, environment: string, federalIdKind: string, federalId: string, number: string, yearMonth: string, series: string, randomCode: string, checkDigit: string }` | none | `invalid_input`, `invalid_check_digit` |

## Normalisation

- C-NORM-1, C-NORM-4, C-NORM-5, C-NORM-6 and C-NORM-7 apply.
- Separators (C-NORM-3): ASCII space only.
- Case (C-NORM-5): ASCII `a`-`z` fold to `A`-`Z` in one step. Letters are allowed only where R5, R6 and R7 say so.
- Length: exactly 50 after normalisation. No padding. The `NFS` prefix is not part of the key and is not accepted.
- Canonical form: 50 characters, upper case, no spaces.
- No display mask in v1.0 (no `format` function).

## Layout

| Positions | Field (`getInfo`) | Content | Source |
|---|---|---|---|
| 1-7 | municipalityCode | IBGE municipality code (cMun), 7 digits | `nfse-nt-009-2026` §2.17 |
| 8 | environment | ambGer, 1 digit | `nfse-nt-009-2026` §2.17 |
| 9 | federalIdKind | tpInsc: `1` CPF, `2` CNPJ | `dr-a16` (cited) |
| 10-23 | federalId | inscFed, 14 characters: a CPF completed with `000` on the left, or a CNPJ (alphanumeric from July 2026) | `nfse-nt-009-2026` §2.1, §2.17 |
| 24-36 | number | nNFSe, 13 digits | `nfse-nt-009-2026` §2.17 |
| 37-40 | yearMonth | AAMM of the issue | `nfse-nt-009-2026` §2.17 |
| 41-45 | series | series of the DPS, 5 characters | `nfse-nt-009-2026` §2.17 |
| 46-49 | randomCode | random code, 4 characters, letters allowed | `nfse-nt-009-2026` §2.17 |
| 50 | checkDigit | DV, Módulo 11 | `dr-a16` (cited) |

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `nfseKey.R1` | After normalisation the value is exactly 50 characters: the NFS-e `id` of 53 positions without the `NFS` prefix | all | `nfse-nt-009-2026` §2.17 (53 positions with `NFS`); `nfse-nt-008-2026` §2.1.1 (cited) | official | read |
| `nfseKey.R2` | The only separator is the ASCII space. Any other character makes the value invalid | all | C-NORM-3, C-NORM-4 | convention | n/a |
| `nfseKey.R3` | ASCII letters fold to upper case before any other check | all | C-NORM-5 | convention | n/a |
| `nfseKey.R4` | Positions 1-9, 24-40 and 50 are ASCII digits. The types of these fields are not in the text read (open point 2) | all | convention; open point 2 | convention | n/a |
| `nfseKey.R5` | Federal identifier: position 9 is `1` (CPF) or `2` (CNPJ), and any other value is invalid. If `1`, positions 10-12 are `000` and positions 13-23 are digits. If `2`, positions 10-21 are `A`-`Z` or `0`-`9` and positions 22-23 are digits | isValid, parse, getInfo | `nfse-nt-009-2026` §2.1 (CNPJ as type C) and §2.17 (CPF completed with `000`), both read; `nfe-ntcj-2025-001` §4 (last two digits of the CNPJ numeric); `dr-a16` (tpInsc values, cited) | consensus | cited |
| `nfseKey.R6` | Positions 46-49 (random code) are ASCII `A`-`Z` or `0`-`9` | all | `nfse-nt-009-2026` §2.17 (código aleatório "permitida a utilização de caracteres alfanuméricos") | official | read |
| `nfseKey.R7` | Positions 41-45 (series of the DPS) are ASCII `A`-`Z` or `0`-`9`. Letters are accepted because the type is not in the text read (open point 2). A key from before NT 009 v1.02 (a 9-digit random code in 41-49) is therefore accepted | all | convention; open point 2 | convention | n/a |
| `nfseKey.R8` | Check digit: take positions 1-49; map each character to its ASCII code minus 48; multiply from the rightmost position by weights 2, 3, … 9, then 2 again; s = Σ; r = s mod 11; dv = 0 if r < 2, else 11 − r. Position 50 must equal dv | isValid, getInfo | `dr-a16` (A16, NFS-e paragraph, cited); same method as `nfe-ntcj-2025-001` Anexo II (read) for NF-e keys | consensus | cited |
| `nfseKey.R9` | `getInfo` returns the fields of the layout table, with `yearMonth` as `YYYY-MM` | getInfo | `nfse-nt-009-2026` §2.17 | official | read |
| `nfseKey.R10` | `yearMonth` reads AAMM as year `20AA` and month `MM` | getInfo | convention | convention | n/a |
| `nfseKey.R11` | `parse` returns the canonical form of a value that satisfies R1 to R7 | parse | C-NORM-6 | convention | n/a |

Remainder map for R8 (no default is assumed):

| r = s mod 11 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| dv | 0 | 0 | 9 | 8 | 7 | 6 | 5 | 4 | 3 | 2 | 1 |

Worked example (`35503082299999999000191000000000012326100000045674`, from `dr-a16`, checked by us):

- Positions 1-49 give s = 766. r = 766 mod 11 = 7. dv = 11 − 7 = 4. Position 50 is `4`: valid.
- The guide example `31062001251235800000112230000000173023019580208160` is a different key. Positions 1-49 give s = 554, r = 4, dv = 7. The guide says 0. The example is wrong, and it is rejected here (see Edge cases).

## Edge cases

- `""` and `"   "`: `isValid` false; `parse` and `getInfo` raise `invalid_input` (R1). Convention.
- The `id` with its prefix, `NFS35503082299999999000191000000000012326100000045674` (53 characters): invalid (R1). The key does not have the prefix.
- A key of 49 or 51 characters: invalid (R1). No padding, no truncation.
- `"35503082299999999000191000000000012326100000045674"` (valid, see Examples).
- A CPF issuer `355030821000529982247250000000000001260700001A1B22` (position 9 `1`, positions 10-12 `000`): valid (R5, R8).
- A CPF issuer without the zeros, `355030821123529982247250000000000001260700001A1B20` (positions 10-12 not `000`; check digit 0 is correct): invalid (R5).
- A CNPJ issuer with letters, `35503082212ABC34501DE350000000000001260700001A1B23` (positions 10-23 `12ABC34501DE35`, letters in 10-21, digits in 22-23): valid (R5, R6, R8).
- A letter in position 1-9 or 24-40, for example `A5503082...`: invalid (R4). Convention.
- Position 9 as `3`: invalid (R5). Only `1` and `2` are federal identifier kinds (dr-a16).
- Lower-case random code, `...A1b2...`: folded and accepted (R3, R6).
- A letter in the series block, `...2610A0001...`: accepted (R7), pending open point 2.
- `31062001251235800000112230000000173023019580208160` (the guide example): 50 characters, but its check digit is wrong. `isValid` false (R8). `getInfo` raises `invalid_check_digit`.
- A value longer than 256 characters: `isValid` false without further work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `35503082299999999000191000000000012326100000045674` | isValid | true | R1, R5, R6, R8 | secondary | `dr-a16` (A16, s = 766, dv = 4), checked by us |
| `35503082299999999000191000000000012326100000045674` | getInfo | `{municipalityCode: "3550308", environment: "2", federalIdKind: "2", federalId: "99999999000191", number: "0000000000123", yearMonth: "2026-10", series: "00000", randomCode: "4567", checkDigit: "4"}` | R9, R10 | secondary | layout of `nfse-nt-009-2026` §2.17 |
| `35503082212ABC34501DE350000000000001260700001A1B23` | isValid | true | R5, R6, R8 | derived | CNPJ issuer with letters, computed with R8 |
| `35503082212ABC34501DE350000000000001260700001A1B23` | getInfo | `{municipalityCode: "3550308", environment: "2", federalIdKind: "2", federalId: "12ABC34501DE35", number: "0000000000001", yearMonth: "2026-07", series: "00001", randomCode: "A1B2", checkDigit: "3"}` | R9, R10 | derived | layout of `nfse-nt-009-2026` §2.17 |
| `355030821000529982247250000000000001260700001A1B22` | isValid | true | R5, R8 | derived | CPF issuer, computed with R8 |
| `31062001251235800000112230000000173023019580208160` | isValid | false | R8 | derived | a guide gives it as valid; its check digit is 7, not 0 |
| `NFS35503082299999999000191000000000012326100000045674` | isValid | false | R1 | convention | 53 characters |
| `35503082299999999000191000000000012326100000045674` | parse | same string | R11 | convention | C-NORM-6 |

Round-trip properties (C-SIG-3): for every `x` with `parse(x)` ok, `isValid(parse(x)) == isValid(x)`.

## Open points

1. **Check digit not in an NFS-e text we read (DEC-60).** R8 comes from `dr-a16` only. NT 008 and NT 009 give the layout and no algorithm. The NFS-e manual that would state it has not been archived. Until it is read, `isValid`, `getInfo` and the check digit are `consensus`, and the `official` label is not claimed. The guide example that computes 7 instead of 0 is a known wrong vector and must not be used.
2. **Types of the other fields (R4, R7).** The text read gives only the random code as alphanumeric. The types of positions 1-9, 24-40 and the series (41-45) are assumed digits or letters as a convention. Reading the NFS-e layout table (not archived) would settle them, and R4 and R7 would then tighten.
3. **Values of tpInsc and ambGer (R5).** The values `1` and `2` for tpInsc come from `dr-a16`. The environment (position 8) is checked as a digit only. `dr-a16` gives `1` for municipality and `2` for the national Sefin, and NT 009 mentions `ambGer` = 2 in a note we read. The value set is not adopted as a rule until the layout table is read.
4. **Municipality code.** Positions 1-7 are not checked against the IBGE municipality table (`data.municipalities`). A check would be a new rule.
5. **Month.** The month in AAMM is not checked to be 01 to 12. No NFS-e source we read states that rule (the NF-e BB05-100 rule is for NF-e keys, `nfeKey`).
6. **NT 008 not read in full.** It is cited only for the 50-position statement (R1). It should be read before the `nfseKey` implementation PR.
