# Municipality (`municipality`)

> Catalog (generated, do not edit): family `territory` · `municipality.getByCode` (official, read), `municipality.getCodeByName` (official, read), `municipality.list` (official, read), `municipality.listByAreaCode` (official, read)
>
> The PT-BR text is normative (C-DOC-1). This file must carry the same rule ids.

## What it is

The IBGE Divisão Territorial Brasileira (DTB) lists the UFs, municipalities, districts and subdistricts. Each municipality has an IBGE code of 7 digits. We use the municipality sheet of the DTB 2025 (data base 31/12/2025) as the source of codes and names: 5,571 municipalities, in the 27 UFs. This doc covers `getByCode`, `getCodeByName`, `list` and `listByAreaCode`.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `ibge-dtb-2025` | IBGE, Divisão Territorial Brasileira 2025 | 1 | File `RELATORIO_DTB_BRASIL_2025_MUNICIPIOS.ods` inside `DTB_2025.zip`; sheet `DTB_Municípios`, rows 8 to 5578 | read | Read on 20/12/2026: 5,571 rows, 7-digit codes with no repeats, 27 UFs. The data base (31/12/2025) is on row 4. The file has no licence. The publication date (30/03/2026) comes only from `dr-partd`. It does not give the rule for the 7th digit (Open points, item 10). |
| `ibge-localidades-api` | IBGE, localities API | 1 | `/estados`: fields `id` and `sigla` | read | Used only for the sigla of each UF (R9). The route `/estados/{UF}/municipios` is not used. |
| `dr-a16` | Secondary research compilation (Dec 2026), A16 NF-e/NFS-e keys | 2 | Section A16 | read | Says the IBGE cMun has 7 digits. The DTB confirms it. Tier 2, support only. |
| `dr-partd` | Secondary research compilation (Dec 2026), Part D | 2 | Listing of the DTB 2025 | read | Gives the publication date (30/03/2026) and says the formal licence is not in the excerpts. Tier 2. |
| `anatel-pgcn` | Anatel, `pgcn.zip` | 1 | `pgcn.zip` (municipality to CN file) | read | Header confirmed. Not used by `getByCode` or `getCodeByName`. Serves `listByAreaCode` (R11, R12). |

What the sources do **not** settle: the rule for matching by name (the decision is DEC-45, not a source) and the special characters in names (Open points, items 2 and 3).

Licence: the DTB file carries no embedded licence. Check completed (see `NOTICE`): reuse, redistribution, and commercial use with attribution (`Fonte: IBGE — Divisão Territorial Brasileira (DTB) 2025 e API de Localidades`) are permitted under Decreto nº 8.777/2016 (Art. 2º III and Art. 3º IV), LAI (Lei nº 12.527/2011, Art. 8º §3º II–III), and Lei nº 9.610/1998 (Art. 8º IV). IBGE territorial products follow CC BY 4.0 where explicitly stated.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `municipality.getByCode` | lookup | `(code: string) -> optional<record<MunicipalityInfo>>` | none | none: the key never raises an error (C-NULL-1) |
| `municipality.getCodeByName` | lookup | `(name: string, uf: string) -> optional<string>` | none | `invalid_argument` (UF); the name never raises an error (R5) |
| `municipality.list` | list | `() -> list<record<MunicipalityInfo>>` | none | none (R10) |
| `municipality.listByAreaCode` | list | `(ddd: string) -> list<record<MunicipalityInfo>>` | none | `invalid_input` (DDD not one of the 67 codes, R11) |

Record `MunicipalityInfo`: `code` (text, 7 digits), `name` (name as published), `uf` (sigla, 2 letters).

The UF is a required argument (C-SIG-9). Without it the name has no meaning: 240 names (with no accents and no case) appear in more than one UF, such as `Pau D'Arco`, which exists in Pará and in Tocantins.

## Normalisation

- Code (`getByCode`): `trim` (C-NORM-2); spaces removed (C-NORM-3, DEC-155); no other separator; ASCII digits only (C-NORM-4); 7 digits (R7). Case does not apply.
- Name (`getCodeByName`): R3.
- UF: C-NORM-9. Two ASCII letters, case-insensitive, trimmed first. Must be one of the 27 siglas of `ibge-localidades-api` (R2).
- Canonical form of the code: the 7 digits, no separator (R1). `getByCode` and `getCodeByName` return that form.
- Data: table `data.municipalities` (`spec/data/municipalities.json`), 5,571 rows, columns `code`, `name`, `uf`, sorted by code. `dataVersion` 2025-12-31 (R8).

## Rules

| Id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `municipality.R1` | The IBGE code has 7 ASCII digits. The 5,571 DTB 2025 codes have 7 digits, and the first two are the UF code | getByCode, getCodeByName, data.municipalities | `ibge-dtb-2025` (sheet `DTB_Municípios`, column H, rows 8 to 5578); `dr-a16` (section A16, Tier 2) | official | read |
| `municipality.R2` | `getCodeByName` requires the UF. A UF that fails C-NORM-9, or is not one of the 27 siglas, returns `invalid_argument`. DEC-45 | getCodeByName | C-SIG-9; C-NORM-9; C-ERR-1; `ibge-localidades-api` (`/estados`) | convention | - |
| `municipality.R3` | Before comparing, the name goes through three steps, in this order: (1) `trim` (C-NORM-2); (2) each run of C-NORM-2 space characters inside the name becomes one U+0020 space; (3) each accented letter in the C-NORM-10 table becomes its unaccented letter, and each ASCII letter A-Z becomes lower case, together with the letters of the table. Both sides (input and data) go through the same steps. No NFD: a decomposed letter does not fold. A letter outside ASCII and the table does not change case | getCodeByName | DEC-45 (ignores case, accents and extra spaces); C-NORM-2; C-NORM-10 (DEC-77) | convention | - |
| `municipality.R4` | Inside one UF, the normalised name (R3) matches at most one municipality. Checked on the DTB 2025: 5,571 rows, no pair collides in the same UF, even with accents and case folded | getCodeByName | No source defines this. Checked on the sheet (Open points, item 4) | convention | - |
| `municipality.R5` | A well-formed key with no match returns `none` (C-NULL-1). Also `none`: a name that is empty after `trim`, a name that is not text, a name with more than 256 code points in the text before `trim` (C-NORM-8), and a name with characters that appear in no municipality (digits, punctuation). The name never raises an error, like the code in R7 | getCodeByName | C-NULL-1; C-NORM-1; C-NORM-8; C-ERR-1 | convention | - |
| `municipality.R6` | The result of `getCodeByName` is the 7-digit code as text, or `none`. DEC-45 | getCodeByName | DEC-45; C-NULL-1; kind table in section 1 (`lookup`: `T` is a record or a string) | convention | - |
| `municipality.R7` | `getByCode`: `trim` (C-NORM-2) and then the removal of spaces (C-NORM-3, DEC-155) come first; other separators are not removed: `3550.308` is `none`. Then, if the result is not exactly 7 ASCII digits (C-NORM-4), the key is malformed and the result is `none`. A 7-digit code that is not in the table is also `none`. It never raises an error (C-NULL-1) | getByCode | C-NORM-2; C-NORM-4; C-NULL-1 | convention | - |
| `municipality.R8` | The table `data.municipalities` has one row per municipality of the DTB 2025 sheet (5,571 rows), with `code` (code as published), `name` (name as published, unedited) and `uf` (sigla, R9). Order: code ascending (C-NULL-2). `dataVersion` 2025-12-31 (the sheet's data base) | getByCode, getCodeByName | `ibge-dtb-2025` (sheet `DTB_Municípios`, rows 8 to 5578) | official | read |
| `municipality.R9` | The `uf` column is the sigla of the UF whose `id` in `/estados` equals the first two digits of the municipality code (e.g. `id` 35 is SP). The UF names in the sheet match the `/estados` names for all 27 UFs | getByCode, getCodeByName, data.municipalities | `ibge-localidades-api` (`/estados`, fields `id` and `sigla`); `ibge-dtb-2025` (sheet, columns A and B) | official | read |
| `municipality.R10` | `list` returns every row of `data.municipalities`: the 5,571 municipalities of the DTB 2025 sheet, each as `MunicipalityInfo` (`code`, `name`, `uf`), sorted by `code` ascending. No filter. The first code is `1100015` (Alta Floresta D'Oeste, RO) and the last is `5300108` (Brasília, DF) | list | `ibge-dtb-2025` (sheet, 5,571 rows); R8; `anatel-pgcn` (the same 5,571 codes, checked 2026-12-22) | official | read |
| `municipality.R11` | `listByAreaCode` takes a DDD (trimmed, and its spaces removed, C-NORM-2, C-NORM-3, DEC-155). A value that is not one of the 67 codes of `areaCode.R1` raises `invalid_input`. Otherwise it returns the `MunicipalityInfo` of every current municipality whose DDD is that code (`areaCode.R2`), sorted by `code` ascending. A DDD that covers two UFs returns the municipalities of both (`61`: 13 rows, DF 1 and GO 12; `42`: 57 rows, PR 56 and SC 1) | listByAreaCode | `anatel-pgcn` (`CN`, `VIGENTE`, see `areaCode.R2`, R4, R6); `ibge-dtb-2025` (name and UF from R8); DEC-139 | official | read |
| `municipality.R12` | The DDD of each municipality comes from `anatel-pgcn` and its name and UF come from `ibge-dtb-2025`. The two sets of 5,571 codes are equal, so every municipality of R10 has one DDD and every DDD row joins to one municipality | list, listByAreaCode | `anatel-pgcn`; `ibge-dtb-2025` (checked on the files, 2026-12-22); DEC-139 | official | read |

No rule computes or checks the 7th digit of the code (Open points, item 10). `getByCode` and `getCodeByName` return the codes from the table as they are.

## Edge cases

- `""` and `"   "` as a name, in UF SP: `none` (R5). Convention.
- A name with 257 code points: `none` (R5, C-NORM-8). A name with 256 code points that does not match: `none` (R5).
- `"São Paulo"`, `"Sao Paulo"`, `"SÃO PAULO"`, `"  sao   PAULO "` and `"São  Paulo"` (two spaces), with UF SP: same code, 3550308 (R3, DEC-45).
- `"Goiânia"` with the tilde as a separate letter (`a` followed by U+0303): `none`, because there is no NFD (R3, C-NORM-10).
- `"Sant’Ana do Livramento"` with a curly apostrophe (U+2019): `none`. Pending decision (Open points, item 2).
- `"Ji Paraná"` with a space in place of the hyphen: `none`. Pending decision (Open points, item 3).
- `"Pau D'Arco"` exists in PA (1505551) and in TO (1716307). The UF decides.
- A real name in the wrong UF, such as `"São Paulo"` with UF `RJ`: `none` (R4, R5).
- UF `XX`, `"sp1"` or `"S P"`: `invalid_argument` (R2, C-NORM-9).
- `getByCode` with `" 3550308 "`: 3550308 (R7, trim). With `"3550.308"`, `"355030"`, `"35503080"`, `"355030A"` or wide digits (`"３５５０３０８"`): `none` (R7).
- `getByCode("9999999")`: `none` (R7, R8). A 7-digit code with no row in the DTB.

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `getByCode("3550308")` | getByCode | `{code: "3550308", name: "São Paulo", uf: "SP"}` | R1, R7, R8, R9 | official | `ibge-dtb-2025`, sheet `DTB_Municípios`, row 3839 |
| `getByCode("5300108")` | getByCode | `{code: "5300108", name: "Brasília", uf: "DF"}` | R8, R9 | official | `ibge-dtb-2025`, row 5578 |
| `getByCode(" 3550308 ")` | getByCode | same as São Paulo | R7 | derived | R7 (trim) |
| `getByCode("9999999")` | getByCode | `none` | R7, R8 | derived | Code with no row in the sheet |
| `getByCode("355030")` | getByCode | `none` | R7 | convention | C-NULL-1 |
| `getByCode("355030A")` | getByCode | `none` | R7 | convention | C-NORM-4 |
| `getByCode(null)` | getByCode | `none` | R7 | convention | C-NULL-1, C-NORM-1 |
| `getCodeByName("São Paulo", "SP")` | getCodeByName | `"3550308"` | R1, R4, R6, R8, R9 | official | `ibge-dtb-2025`, row 3839 |
| `getCodeByName("Sao Paulo", "SP")` | getCodeByName | `"3550308"` | R3 | derived | R3 (accent folded) |
| `getCodeByName("  sao   PAULO ", "sp")` | getCodeByName | `"3550308"` | R2, R3 | derived | R2, R3 (case, space, lower-case UF) |
| `getCodeByName("São  Paulo", "SP")` | getCodeByName | `"3550308"` | R3 | derived | R3 (inner space) |
| `getCodeByName("Brasília", "DF")` | getCodeByName | `"5300108"` | R8 | official | `ibge-dtb-2025`, row 5578 |
| `getCodeByName("Goiânia", "GO")` | getCodeByName | `"5208707"` | R8 | official | `ibge-dtb-2025`, row 5426 |
| `getCodeByName("Goiania", "GO")` | getCodeByName | `"5208707"` | R3 | derived | R3 (accent folded) |
| `getCodeByName("Ji-Paraná", "RO")` | getCodeByName | `"1100122"` | R8 | official | `ibge-dtb-2025`, row 31 |
| `getCodeByName("Pau D'Arco", "PA")` | getCodeByName | `"1505551"` | R4, R8 | official | `ibge-dtb-2025`, row 249 |
| `getCodeByName("Pau D'Arco", "TO")` | getCodeByName | `"1716307"` | R4, R8 | official | `ibge-dtb-2025`, row 412 |
| `getCodeByName("Pau d'Arco", "PA")` | getCodeByName | `"1505551"` | R3 | derived | R3 (case) |
| `getCodeByName("Sant'Ana do Livramento", "RS")` | getCodeByName | `"4317103"` | R8 | official | `ibge-dtb-2025`, row 4985 |
| `getCodeByName("Sant’Ana do Livramento", "RS")` | getCodeByName | `none` | R3 | convention | Curly apostrophe does not fold (pending, item 2) |
| `getCodeByName("Ji Paraná", "RO")` | getCodeByName | `none` | R3 | convention | Space in place of the hyphen does not match (pending, item 3) |
| `getCodeByName("Goiânia" with decomposed tilde, "GO")` | getCodeByName | `none` | R3 | convention | No NFD (C-NORM-10) |
| `getCodeByName("São Paulo", "RJ")` | getCodeByName | `none` | R4, R5 | derived | No São Paulo in RJ's list |
| `getCodeByName("Cidade Inexistente", "SP")` | getCodeByName | `none` | R5 | derived | No row in the sheet |
| `getCodeByName("São Paulo", "XX")` | getCodeByName | error `invalid_argument` | R2 | convention | C-NORM-9 |
| `getCodeByName("", "SP")` | getCodeByName | `none` | R5 | convention | C-NULL-1 |
| `getCodeByName(null, "SP")` | getCodeByName | `none` | R5 | convention | C-NULL-1, C-NORM-1 |
| `getCodeByName("", "XX")` | getCodeByName | error `invalid_argument` | R2, R5 | convention | C-SIG-12: the UF comes before the name |

## Open points

1. **DTB licence.** Resolved (DEC-66): `DTB_2025.zip` carries no embedded licence file, but the dataset is Brazilian open public data (Decreto nº 8.777/2016, Art. 2º III and Art. 3º IV; LAI Lei nº 12.527/2011, Art. 8º §3º II–III; Lei nº 9.610/1998, Art. 8º IV; IBGE territorial-data precedent under CC BY 4.0). Commercial use, redistribution, and reformatting in MIT packages are permitted with attribution. Attribution is recorded in the root `NOTICE` file (`Fonte: IBGE — Divisão Territorial Brasileira (DTB) 2025 e API de Localidades`).
2. **Curly apostrophe (U+2019).** Pending decision DEC-86. Recommendation: do not fold. C-NORM-10 folds only accents, by its table, and nothing else. The data uses only the straight apostrophe (U+0027), so `’` gives `none`. Option: fold `’` to `'` in step 3 of R3.
3. **Hyphen and space.** Pending decision DEC-86. Recommendation: do not turn a hyphen into a space. The DTB writes `Ji-Paraná` and `Olhos-d'Água` with a hyphen. Option: treat hyphen and space as the same character in step 3 of R3.
4. **Two municipalities with the same name in one UF.** No case in the DTB 2025: R4 holds. Recommendation: the `core` build fails if a future release has a collision, so R4 always holds. If some release needs a rule for a collision (pending decision DEC-86), the options are `none`, the lowest code, or a new error kind. There is no rule for it today.
5. **Anatel code column (resolved).** The `CO_MUNICIPIO` of `pgcn.zip` is the 7-digit IBGE code: its 5,571 current codes equal the DTB 2025 set (R12). It does not affect `getByCode` or `getCodeByName`.
6. **`listByAreaCode` (resolved).** Specified in R11, with the DDD rules of `areaCode` (DEC-139).
7. **Data version.** `dataVersion` is 2025-12-31, the data base printed on the sheet. C-VER-3 says publication date. The publication date (30/03/2026) comes only from `dr-partd`, Tier 2. Confirm which to use. If it is the publication date, only the `dataVersion` field changes.
8. **Alternative source.** Resolved: `data.municipalities` comes only from the DTB sheet. The localities API is used only for the sigla (R9).
9. **`list` (resolved).** R10 defines the list as the 5,571 rows of the DTB 2025 sheet, in code order. The cases assert the count, the first code and the last code.
10. **7th digit of the code.** A review says the 7th digit is a check digit: weights 1,2,1,2,1,2 on the first six digits, the digits of each product summed, DV = (10 − total mod 10) mod 10. The formula matches 5,562 of the 5,571 codes. The 9 that do not match: 2201919, 2201988, 2202251, 2611533, 3117836, 3152131, 4305871, 5203939, 5203962. So no function checks the digit. No source with the text of the rule has been read.
