# Area code, DDD (`areaCode`)

> Catalog (generated, do not edit): family `territory` · `areaCode.getByMunicipalityCode` (official, read, no contract yet), `areaCode.getInfo` (official, read, no contract yet), `areaCode.listByState` (official, read, no contract yet)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

The DDD is the 2-digit area code that starts a Brazilian telephone number (see `phone`). Anatel assigns it to municipalities. The current table has 67 codes, and each current municipality has exactly one. A DDD does not match a state: four codes cover two states each (42, 47 and 49 cover PR and SC; 61 covers DF and GO). The data comes from one Anatel file, `pgcn.zip` (table `Codigos_Nacionais.csv`), which gives the DDD (`CN`) of each municipality (`CO_MUNICIPIO`, the IBGE 7-digit code) and a current flag (`VIGENTE`).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `anatel-pgcn` | Anatel `pgcn.zip`, file `Codigos_Nacionais.csv` (municipality to CN), fetched 2026-12-20 | 1 | columns `CO_MUNICIPIO`, `SG_UF`, `CN`, `VIGENTE` | read | Archived in `spec/evidence/anatel-pgcn.zip`. Read in full on 2026-12-20: 5,585 rows, of which 5,571 have `VIGENTE` = `Sim`. The file has no date of its own. Its `CO_MUNICIPIO` set equals the IBGE DTB 2025 set (see `ibge-dtb-2025`). |
| `ibge-dtb-2025` | IBGE, Divisão Territorial Brasileira 2025 | 1 | municipality codes | read | The 5,571 current municipality codes of `pgcn` equal the DTB 2025 set, checked on 2026-12-22. |
| `anatel-res-749-2022` | Resolução Anatel 749/2022 (Regulamento de Numeração) | 1 | arts. 11-12 | read | Has no DDD list. Gives the number lengths that `phone` uses. Does not give the municipality to DDD table. |
| `dr-a11` | Secondary research compilation (Dec 2026), section A11 (phones and 67 DDDs) | 2 | section A11 | read | Its 67-code table matches the `CN` column of `pgcn` exactly (checked 2026-12-22). Its notes on 42, 47, 49 and 61 also match the file. |

What the sources do **not** settle: the date of the table (the file has none, see R8), and the rule that tells a DDD apart from a trunk prefix (out of scope, `phone` Open point 4).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `areaCode.getByMunicipalityCode` | lookup | `(code: string) -> optional<string>` | none | none: the key never raises an error (C-NULL-1) |
| `areaCode.getInfo` | inspect | `(ddd: string) -> record<AreaCodeInfo>` | none | `invalid_input` (not one of the 67 codes) |
| `areaCode.listByState` | list | `(uf: string) -> list<string>` | none | `invalid_argument` (UF fails C-NORM-9 or is not one of the 27) |

Record `AreaCodeInfo`: `ddd` (text, 2 digits), `states` (list of UF siglas, sorted, no repeats; one or two items).

## Normalisation

- `ddd`: C-NORM-2 (trim) and C-NORM-3 (spaces at any position), then exactly 2 ASCII digits (C-NORM-4). No other separators. Only the 67 codes of R2 are valid. C-NORM-7: no padding, so `"9"` is not `"09"`.
- `code` (municipality): C-NORM-2 (trim) and C-NORM-3 (spaces at any position), then exactly 7 ASCII digits (C-NORM-4). Hyphens and other separators are not removed (R3).
- `uf`: C-NORM-9 (two letters, case-insensitive, trimmed).

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `areaCode.R1` | The DDD table has 67 codes: the `CN` values of the current rows (`VIGENTE` = `Sim`) of `pgcn`. They are 11-19, 21, 22, 24, 27, 28, 31-35, 37, 38, 41-49, 51, 53-55, 61-69, 71, 73-75, 77, 79, 81-89, 91-99 | all functions | `anatel-pgcn` (`CN`, current rows); `dr-a11` (same 67 codes) | official | read |
| `areaCode.R2` | Each current municipality has exactly one DDD: the `CN` of its current row. No municipality has two. The current rows cover the 5,571 municipalities of the DTB 2025 | getByMunicipalityCode, listByState, getInfo | `anatel-pgcn` (5,571 current rows, one `CN` each); `ibge-dtb-2025` (same codes) | official | read |
| `areaCode.R3` | `getByMunicipalityCode`: trim the key and remove its spaces (C-NORM-2, C-NORM-3). If the result is not exactly 7 ASCII digits, the result is `none`. If the code is a current municipality, the result is its DDD as text. A code that is not a current municipality is `none`. Rows with `VIGENTE` = `Não` are not used (R7). It never raises an error | getByMunicipalityCode | `anatel-pgcn` (`CO_MUNICIPIO`, `CN`, `VIGENTE`); C-NULL-1 | official | read |
| `areaCode.R4` | `getInfo`: trim the DDD and remove its spaces (C-NORM-2, C-NORM-3). A value that is not one of the 67 codes of R1 raises `invalid_input`. Otherwise `states` lists the `SG_UF` of every current row with that `CN`, sorted, with no repeats. Result: `{ddd, states}` | getInfo | `anatel-pgcn` (`SG_UF`, `CN`); C-SIG-6 (inspect needs a valid value) | official | read |
| `areaCode.R5` | `listByState`: the UF must pass C-NORM-9 and be one of the 27 siglas, else `invalid_argument`. The result is every DDD with at least one current row in that UF, as text, sorted by number, with no repeats | listByState | `anatel-pgcn` (`SG_UF`, `CN`); C-NORM-9 | official | read |
| `areaCode.R6` | A DDD can cover two UFs: 42, 47 and 49 cover PR and SC, and 61 covers DF and GO. These are the only four such codes in the current rows. So `listByState("PR")` includes 42, 47 and 49, and `getInfo("61")` has `states` `["DF", "GO"]` | getInfo, listByState | `anatel-pgcn` (`SG_UF` per `CN`) | official | read |
| `areaCode.R7` | Rows with `VIGENTE` = `Não` (14 rows in the file) are not used by any function. They are municipalities or codes whose validity ended, with an end date in `DT_FIM_VIGENCIA` | all functions | `anatel-pgcn` (`VIGENTE`) | convention | - |
| `areaCode.R8` | `data.areaCodes` has the `dataVersion` `2026-12-20`, the date the file was fetched, because the file has no date of its own. A new fetch with a different file is a new data release (C-VER-3) | data table | DEC-139 (the same rule as DEC-111 for the bank list); C-VER-3 | convention | - |

## Edge cases

- `""` and `"   "` as DDD: `getInfo` raises `invalid_input` (R4). `getByMunicipalityCode` returns `none` (R3).
- `"9"`, `"091"`, `"1"`: not 2 digits: `getInfo` raises `invalid_input` (R4, C-NORM-7).
- `"10"`, `"20"`, `"00"`: two digits, but not in the 67 (R1): `getInfo` raises `invalid_input`.
- `"11 "` (trailing space): trimmed, then valid (R4).
- `"１１"` (fullwidth digits): invalid (C-NORM-4): `getInfo` raises `invalid_input`.
- `"1100015 "` (code with a trailing space): trimmed, then looked up (R3).
- `"1100 015"` (space inside): the spaces are removed, then looked up as `"1100015"` (R3).
- `"110001"` (6 digits) and `"11000150"` (8 digits): `none` (R3).
- `"1100-015"` (hyphen): `none` (R3). The hyphen is not removed.
- `"5300108"` (Brasília): `"61"` (R3). `getInfo("61")`: `states` `["DF", "GO"]` (R4, R6).
- `listByState("df")`: `["61"]` (C-NORM-9 case-insensitive).
- `listByState("XX")`: `invalid_argument` (R5).
- The 14 rows with `VIGENTE` = `Não`: not returned, even though they have a DDD (R7).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `"1100015"` | getByMunicipalityCode | `"69"` | R3 | official | `anatel-pgcn`, current row for Alta Floresta D'Oeste (RO) |
| `"5300108"` | getByMunicipalityCode | `"61"` | R3, R6 | official | `anatel-pgcn`, current row for Brasília (DF) |
| `"3550308"` | getByMunicipalityCode | `"11"` | R3 | official | `anatel-pgcn`, current row for São Paulo (SP) |
| `"110001"` | getByMunicipalityCode | `none` | R3 | derived | 6 digits |
| `"42"` | getInfo | `{ddd: "42", states: ["PR", "SC"]}` | R4, R6 | official | `anatel-pgcn` (`CN` 42) |
| `"61"` | getInfo | `{ddd: "61", states: ["DF", "GO"]}` | R4, R6 | official | `anatel-pgcn` (`CN` 61) |
| `"11"` | getInfo | `{ddd: "11", states: ["SP"]}` | R4 | official | `anatel-pgcn` (`CN` 11) |
| `"10"` | getInfo | `invalid_input` | R4 | derived | not one of the 67 (R1) |
| `"DF"` | listByState | `["61"]` | R5 | official | `anatel-pgcn` (`SG_UF` DF) |
| `"PR"` | listByState | `["41", "42", "43", "44", "45", "46", "47", "49"]` | R5, R6 | official | `anatel-pgcn` (`SG_UF` PR) |
| `"SC"` | listByState | `["42", "47", "48", "49"]` | R5, R6 | official | `anatel-pgcn` (`SG_UF` SC) |
| `"XX"` | listByState | `invalid_argument` | R5 | derived | C-NORM-9 |

Counts (checked 2026-12-22 on the current rows): DDD 11 covers 64 municipalities, DDD 42 covers 57 (PR 56, SC 1), DDD 49 covers 150, DDD 61 covers 13 (DF 1, GO 12). The 67 codes and the 5,571 municipalities add up.

## Open points

1. **Date of the table (DEC-139).** The file has no date. R8 uses the fetch date, 2026-12-20. Open: is there an Anatel date for this table? If there is, use it as `dataVersion`.
2. **Non-current rows (R7).** The 14 rows with `VIGENTE` = `Não` are not used. Open: confirm that no product needs codes that were valid in the past (for example, a historic lookup).
3. **Trunk and carrier prefixes.** Not in this table. See `phone` Open point 4.
4. **Activity.** A DDD being in the table does not say the code is in use or assigned today. Open: none, the same as `phone` Open point 13.
