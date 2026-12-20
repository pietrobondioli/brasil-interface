# Municipality (`municipality`)

> Provenance: **consensus** · Source status: **report** · Family: `territory` · Catalog: `municipality.getCodeByName` (this phase); `municipality.getByCode`, `municipality.list`, `municipality.listByAreaCode` (later phase) · Status: ship
>
> The catalog says `official` and `read`. The reports say otherwise: the DTB was not read. See Open points, item 1.
>
> The PT-BR text is normative (C-DOC-1). This file must carry the same rule ids.

## What it is

The IBGE Divisão Territorial Brasileira (DTB) lists the UFs, municipalities, districts and subdistricts. Each municipality has an IBGE code of 7 digits. We use the DTB 2025 as the source of names and codes. The files have not been read yet, so no code has been checked (R1, R4).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `ibge-dtb-2025` | IBGE, Divisão Territorial Brasileira 2025 | 1 | `R/deep-research.txt` Part D (lines 1210-1220, published 30/03/2026); `R/sources-5.md` line 125 (URL no. 44) | report | Zip `DTB_2025.zip` with 8 files (municipalities, districts, subdistricts; .ods and .xls). The listing was confirmed. The files were not read. |
| `ibge-localidades-api` | IBGE, localities API | 1 | `R/apis.md` line 23 (`/estados/35/municipios`); `R/sources-4.md` no. 13 (UFs) | read | The municipalities route returned 200, JSON, 284 KB. The content was not read. Possible alternative source (Open points, item 6). The UF list was read. |
| `anatel-pgcn` | Anatel, `pgcn.zip` | 1 | `R/sources-5.md` line 128 (URL no. 47); `R/summary.md` impact 17 | read | Header confirmed: `CO_MUNICIPIO, SG_UF, NO_UF, NO_MUNICIPIO, CN, DT_INICIO_VIGENCIA, DT_FIM_VIGENCIA`. UTF-8 with BOM. Serves `listByAreaCode` (later phase). The catalog lists it for `getCodeByName`, but it does not define name matching. |
| `dr-a16` | Deep research, section A16 (NF-e and NFS-e keys) | 2 | `R/deep-research.txt` line 487 | read | Says the IBGE cMun has 7 digits, inside the NFS-e key. It is the only reading we have on the code length. Tier 2. |

What the sources do **not** settle: the code of each municipality (the DTB was not read), the rule for matching by name (no source), and whether the Anatel `CO_MUNICIPIO` is the IBGE code (Open points, item 5).

Do not cite `sources-5.md` line 36 ("Yes for codes") as proof of codes. The same line says the DTB files were not parsed.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `municipality.getCodeByName` | lookup | `(name: string, uf: string) -> string \| none` (proposal, see Open points, item 3) | none | `invalid_argument` (UF); `invalid_input` (empty name or over 256 characters); `none` (no match) |
| `municipality.getByCode` | lookup | behaviour doc: later phase | | |
| `municipality.list` | list | behaviour doc: later phase | | |
| `municipality.listByAreaCode` | list | behaviour doc: later phase | | |

The UF is an explicit argument (C-SIG-9). Without it the name has no meaning: municipality names repeat across UFs.

## Normalisation

- Name (convention, no source; R3): `trim` (C-NORM-2); internal runs of spaces become one space; case ignored; accents ignored.
- Characters allowed in a name: no source we read defines this (Open points, item 2).
- UF: C-NORM-9. Two ASCII letters, case-insensitive, no spaces. Must be one of the UFs in the IBGE state list (`ibge-localidades-api`).
- Code: 7 ASCII digits (R1). Canonical form: the 7 digits, no separator.
- Data version: DTB 2025, published 30/03/2026 (`deep-research.txt`, Part D). C-VER-3 asks for this `dataVersion` once the file is read.

## Rules

| Id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `municipality.R1` | The IBGE municipality code has 7 ASCII digits | getCodeByName | `dr-a16` (`deep-research.txt` line 487, cMun with 7 positions); `ibge-dtb-2025` (codes not checked) | consensus | report |
| `municipality.R2` | `getCodeByName` requires the UF. A UF that fails C-NORM-9, or is not an IBGE UF, returns `invalid_argument` | getCodeByName | C-SIG-9; C-NORM-9; C-ERR-1 (`invalid_argument`); `ibge-localidades-api` (UF list) | convention | - |
| `municipality.R3` | Before comparing, the name goes through: `trim`; internal spaces become one; case ignored; accents ignored | getCodeByName | No source. Proposed convention. C-NORM-5 asks each domain to state its case rule, and here the choice is ours | convention | - |
| `municipality.R4` | Inside one UF, the normalised name matches at most one municipality | getCodeByName | No source read. `ibge-dtb-2025` not checked | convention | unconfirmed |
| `municipality.R5` | A well-formed name with no match returns `none` (C-NULL-1). A well-formed name is one that is not empty after `trim` and has at most 256 characters. An empty or long name returns `invalid_input` | getCodeByName | C-NULL-1; C-NORM-8; C-ERR-1 | convention | - |
| `municipality.R6` | The result is the 7-digit code as text | getCodeByName | Proposal. The `lookup` kind (section 1 kind table) says `Record \| none` (conflict, see Open points, item 3) | convention | - |

No digit algorithm: there is no sum or remainder map to show.

## Edge cases

- `""` and `"   "`: `invalid_input` (R5). Convention.
- A name over 256 characters: `invalid_input` (R5, C-NORM-8). Convention.
- `"Sao Paulo"`, `"São Paulo"` and `"  sao   PAULO "` (same UF): same result (R3). Convention. The code is pending the DTB.
- A real name in another UF that has no municipality with that name: `none` (R4, R5). Pending the DTB.
- UF `XX`, `"sp1"` or `"S P"`: `invalid_argument` (R2, C-NORM-9). Convention.
- A name with digits (`"Sao Paulo 2"`): there is no character rule yet. See Open points, item 2.
- Two municipalities with the same name in one UF: if that happens, R4 does not hold. See Open points, item 4.

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `getCodeByName("Cidade Inexistente", "SP")` | getCodeByName | `none` | R5 | convention | Well-formed name with no match. Check against the DTB before closing |
| `getCodeByName("Sao Paulo", "XX")` | getCodeByName | error `invalid_argument` | R2 | convention | C-NORM-9 |
| `getCodeByName("", "SP")` | getCodeByName | error `invalid_input` | R5 | convention | C-NORM-8 |
| `getCodeByName("  sao   PAULO ", "sp")` | getCodeByName | São Paulo code in the DTB (pending) | R2, R3 | convention | No report gives the code. Fill in after reading the DTB |
| `getCodeByName("Sao Paulo", "RJ")` | getCodeByName | `none` if no municipality with that name exists in RJ (pending) | R4, R5 | convention | Pending the DTB |

No municipality code appears in the reports. So the examples that return a code are pending. I did not invent codes.

## Open points

1. **The DTB was not read, and the catalog label does not match that.** The catalog says `official` and `read` for `municipality.getCodeByName` and for the `data.municipalities` package. `sources.json` says `report` for `ibge-dtb-2025`, with the note "Files not parsed". `sources-5.md` says "Yes for codes" and, on the same line, "DTB files not parsed". Without reading the DTB, no code was checked. The `official` label only fits after that reading. Pietro: decide. I did not change the catalog.
2. **Name rules (R3, R4).** Case, accents, spaces, hyphens, apostrophes and digits: no source defines them. The R3 proposal covers only the first three. Pietro: confirm or change, and say which characters a name may have.
3. **Return type (R6).** The kind table (section 1, `lookup`) says `Record \| none`. The proposal is the code as text. That conflicts with the convention, and I did not change the convention. Pietro: choose. If the choice is `Record`, the field is `ibgeCode` (C-NAME-5).
4. **Same name twice in one UF.** We do not know whether it happens. C-ERR-1 has no error kind for ambiguity. Options: return the first, raise an error, or return a list. Pietro decides after the DTB is read.
5. **Is the Anatel `CO_MUNICIPIO` the 7-digit IBGE code?** Only the `pgcn.zip` header was read. `getCodeByName` does not use this column. Only `listByAreaCode` (later phase) does. Confirm when the CSV is read.
6. **Alternative source.** The `/estados/{UF}/municipios` route of the localities API returned 200 in JSON (`apis.md` line 23). Its content was not read. Pietro: decide whether the DTB, the API or both feed `data.municipalities` (the catalog lists only `ibge-dtb-2025`).
7. **Examples with codes are pending.** Without the DTB read, no municipality code can go into the doc as a verified example.
8. **Data version.** DTB 2025 (published 30/03/2026) goes in as `dataVersion` (C-VER-3) once the file is read.
9. **Later phase.** `getByCode`, `list` and `listByAreaCode` have no rules in this doc.
