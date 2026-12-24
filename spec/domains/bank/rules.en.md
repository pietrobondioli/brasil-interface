# STR participants (`bank`)

> Catalog (generated, do not edit): family `payments` · `bank.getByCode` (official, read), `bank.getByIspb` (official, read), `bank.list` (official, read)

> The PT-BR text is normative (C-DOC-1). This text must carry the same rule ids as `rules.pt-br.md`.

## What it is

The STR participants (Sistema de Transferência de Reservas, the reserve transfer system) are the institutions of the Brazilian payment system. Each one has an ISPB, an 8-digit identifier. A participant that takes part in clearing also has a 3-digit code (`Número_Código`, the former COMPE code). The official list is the file `ParticipantesSTR.csv`, published by the BCB, with 474 data rows.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `bcb-participantes-str` | `ParticipantesSTR.csv`, list of STR participants (BCB) | 1 | Columns `ISPB`, `Nome_Reduzido`, `Número_Código`, `Participa_da_Compe`, `Acesso_Principal`, `Nome_Extenso`, `Início_da_Operação` | read | Read from the archived file: UTF-8 with BOM, 474 data rows, no repeated ISPB. ODbL licence (DEC-66): delivery carries the notice. The file has no publication date or version |

What the source **does not** settle: the date or version of the file, and whether a clearing code has any rule beyond being 3 digits. The `Número_Código` column has `n/a` in 7 rows and `0` in 3 rows (DEC-110).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `bank.getByCode` | lookup | `(code: string) -> Bank \| none` | none | none (returns `none`) |
| `bank.getByIspb` | lookup | `(ispb: string) -> Bank \| none` | none | none (returns `none`) |
| `bank.list` | list | `() -> list<Bank>` | none | none (an empty list is possible only if the data is empty) |

## Normalisation

- C-NORM-1, C-NORM-2, C-NORM-4 and C-NORM-7 apply. C-NORM-5 does not (digits only).
- Separators (C-NORM-3): the ASCII space, at any position: the ends by C-NORM-2, the inside by C-NORM-3 (DEC-155). No other separator.
- Alphabet: ISPB, 8 ASCII digits. Code, 3 ASCII digits.
- No padding (C-NORM-7): `1` is not `001`, and `0000000` (7 digits) is not an ISPB.
- Canonical form: ISPB `00000000`; code `001`.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `bank.R1` | Every ISPB in the file has 8 ASCII digits. Only an 8-digit value can match a row | getByIspb | `bcb-participantes-str` (column `ISPB`: 474 values of 8 digits) | official | read |
| `bank.R2` | A value with no row gives `none`, for any reason (empty, wrong length after the spaces go, letters, another symbol, not a string). Spaces are removed first (C-NORM-3, DEC-155). It never raises | getByCode, getByIspb | C-NULL-1 | convention | n/a |
| `bank.R3` | `getByIspb` returns the row whose ISPB equals the key. The ISPB does not repeat in the file | getByIspb | `bcb-participantes-str` (column `ISPB`, no repeats) | official | read |
| `bank.R4` | A clearing code has 3 digits. 464 rows have a code. The 7 rows with `n/a` and the 3 rows with `0` (Balcão B3, Câmara B3 and Câmbio B3) have no code (DEC-110) | getByCode | `bcb-participantes-str` (column `Número_Código`); DEC-110 | official | read |
| `bank.R5` | `getByCode` returns the row whose 3-digit code equals the key. The 464 codes are unique | getByCode | `bcb-participantes-str` (column `Número_Código`) | official | read |
| `bank.R6` | `list` returns the 474 rows of the file | list | `bcb-participantes-str` (474 data rows) | official | read |
| `bank.R7` | `list` sorts by the ISPB key, in ascending string order (C-NULL-2) | list | C-NULL-2 | convention | n/a |
| `bank.R8` | The returned record has: ISPB; short name; code (or `none`, R4); whether it takes part in clearing (`true` for `Sim`, `false` for `Não`); main access (`RSFN` or `Internet`); full name; and the start date as ISO `YYYY-MM-DD`, converted from `dd/mm/yyyy` | getByCode, getByIspb, list | `bcb-participantes-str` (header); date conversion: convention | convention | n/a |

## Edge cases

- `" 001 "`: valid after trimming (C-NORM-2). Returns Banco do Brasil.
- `"1"` and `"01"`: no row (C-NORM-7). `none`.
- `"000"`: no row has this code. `none` (R5).
- `"0"`: the code of the rows Balcão B3, Câmara B3 and Câmbio B3. The DEC-110 recommendation is that these rows have no code, so `getByCode("0")` gives `none`.
- `"n/a"`: not a code. `none`.
- `"0000000"` (7 digits) and `"000000000"` (9 digits) as an ISPB: `none` (R1, R2).
- `"28719664"` (ISPB of Balcão B3): returns the row, with code `none` (R4, DEC-110).
- `"00038166"` (ISPB of Bacen, code `n/a`): returns the row, with code `none`.
- A key with letters or full-width digits (for example `"１２３"`): `none` (C-NORM-4, R2).
- A key of more than 256 characters: `none` without further work (C-NORM-8).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `001` | getByCode | ISPB `00000000`, `BCO DO BRASIL S.A.` | R5, R8 | official | `bcb-participantes-str` (row 1) |
| `341` | getByCode | ISPB `60701190`, `ITAÚ UNIBANCO S.A.` | R5, R8 | official | `bcb-participantes-str` |
| `104` | getByCode | ISPB `00360305`, `CAIXA ECONOMICA FEDERAL` | R5, R8 | official | `bcb-participantes-str` |
| `00000000` | getByIspb | `BCO DO BRASIL S.A.`, code `001` | R3, R8 | official | `bcb-participantes-str` |
| `00038166` | getByIspb | `Bacen`, code `none` | R3, R4 | official | `bcb-participantes-str` (code `n/a`) |
| `28719664` | getByIspb | `Balcão B3`, code `none` | R3, R4 | official | `bcb-participantes-str` (code `0`, DEC-110) |
| `1` | getByCode | `none` | R2 | derived | C-NORM-7 |
| `000` | getByCode | `none` | R5 | derived | no row has this code |
| `0000000` | getByIspb | `none` | R1, R2 | derived | 7 digits |
| (no input) | list | 474 rows, the first is `00000000` | R6, R7 | official | `bcb-participantes-str` |

## Open points

1. **Code `0`** (DEC-110). Three rows have `0` in the code column. A COMPE code has 3 digits, and `0` is not one. The recommendation is that these rows have no code. The alternative is to keep `0` as a code.
2. **Date of the file** (C-VER-3). The CSV carries no publication date or version. The fetch date (20/12/2026) is ours, not the source's. Until the BCB states a date, the data version is the fetch date (DEC-111).
3. **ODbL licence** (DEC-66). The file is ODbL. Delivery needs the notice. The licence text is not archived; the reference is the ODbL licence itself.
4. **Rate of change.** The participant list changes over time. The archived file is dated 2026-12-20. This version has no update method.
