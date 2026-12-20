# Municipality (`municipality`)

> Catalog (generated, do not edit): family `territory` · `municipality.getByCode` (pending), `municipality.getCodeByName` (pending), `municipality.list` (pending), `municipality.listByAreaCode` (pending)
>
> The PT-BR text is normative (C-DOC-1). This file must carry the same rule ids.

## What it is

The IBGE Divisão Territorial Brasileira (DTB) lists the UFs, municipalities, districts and subdistricts. Each municipality has an IBGE code of 7 digits. We use the DTB 2025 as the source of names and codes. The files have not been read yet, so no code has been checked (R1, R4).

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `ibge-dtb-2025` | IBGE, Divisão Territorial Brasileira 2025 | 1 | Listing in `dr-partd` (Part D, published 30/03/2026) | cited | Zip `DTB_2025.zip` with 8 files (municipalities, districts, subdistricts; .ods and .xls). The listing was confirmed. The files were not read. |
| `ibge-localidades-api` | IBGE, localities API | 1 | `/estados` (UFs); `/estados/35/municipios` (municipalities) | read | The municipalities route returned 200, JSON, 284 KB. The content was not read. Possible alternative source (Open points, item 6). The UF list was read. |
| `anatel-pgcn` | Anatel, `pgcn.zip` | 1 | `pgcn.zip` (municipality to CN file) | read | Header confirmed: `CO_MUNICIPIO, SG_UF, NO_UF, NO_MUNICIPIO, CN, DT_INICIO_VIGENCIA, DT_FIM_VIGENCIA`. UTF-8 with BOM. Serves `listByAreaCode`, which has no behaviour doc yet. The catalog lists it for `getCodeByName`, but it does not define name matching. |
| `dr-a16` | Secondary research compilation (Dec 2026), A16 NF-e/NFS-e keys | 2 | Section A16 | read | Says the IBGE cMun has 7 digits, inside the NFS-e key. It is the only reading we have on the code length. Tier 2. |

What the sources do **not** settle: the code of each municipality (the DTB was not read), the rule for matching by name (no source), and whether the Anatel `CO_MUNICIPIO` is the IBGE code (Open points, item 5).

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `municipality.getCodeByName` | lookup · **pending** | `(name: string, uf: string) -> string \| none` (proposal, see Open points, item 3) | none | `invalid_argument` (UF); `invalid_input` (empty name or over 256 characters); `none` (no match) |
| `municipality.getByCode` | lookup · **pending** | no behaviour doc yet | | |
| `municipality.list` | list · **pending** | no behaviour doc yet | | |
| `municipality.listByAreaCode` | list · **pending** | no behaviour doc yet | | |

The UF is an explicit argument (C-SIG-9). Without it the name has no meaning: municipality names repeat across UFs.

## Normalisation

- Name (convention, no source; R3): `trim` (C-NORM-2); internal runs of spaces become one space; case and accents folded by the C-NORM-10 table (DEC-77).
- Characters allowed in a name: no source we have defines this (Open points, item 2).
- UF: C-NORM-9. Two ASCII letters, case-insensitive, no spaces. Must be one of the UFs in the IBGE state list (`ibge-localidades-api`).
- Code: 7 ASCII digits (R1). Canonical form: the 7 digits, no separator.
- Data version: DTB 2025, published 30/03/2026 (`dr-partd`, Part D). C-VER-3 asks for this `dataVersion` once the file is read.

## Rules

| Id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `municipality.R1` | The IBGE municipality code has 7 ASCII digits | getCodeByName | `dr-a16` (section A16, cMun with 7 positions); `ibge-dtb-2025` (codes not checked) | consensus | cited |
| `municipality.R2` | `getCodeByName` requires the UF. A UF that fails C-NORM-9, or is not an IBGE UF, returns `invalid_argument` | getCodeByName | C-SIG-9; C-NORM-9; C-ERR-1 (`invalid_argument`); `ibge-localidades-api` (UF list) | convention | - |
| `municipality.R3` | Before comparing, the name goes through: `trim`; internal spaces become one; case and accents folded by the C-NORM-10 table (DEC-77) | getCodeByName | No source. Proposed convention. C-NORM-5 asks each domain to state its case rule, and here the choice is this library's | convention | - |
| `municipality.R4` | Inside one UF, the normalised name matches at most one municipality | getCodeByName | No source yet. `ibge-dtb-2025` not checked | convention | unconfirmed |
| `municipality.R5` | A well-formed name with no match returns `none` (C-NULL-1). A well-formed name is one that is not empty after `trim` and has at most 256 characters. An empty or long name returns `invalid_input` | getCodeByName | C-NULL-1; C-NORM-8; C-ERR-1 | convention | - |
| `municipality.R6` | The result is the 7-digit code as text | getCodeByName | Proposal. The kind table (section 1, `lookup`) says `Record \| none` (conflict, see Open points, item 3) | convention | - |

The 7th digit of the IBGE code is reported to be a check digit (open point 10). No rule here computes or checks it: `getCodeByName` returns codes from the DTB table as they are.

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
| `getCodeByName("Cidade Inexistente", "SP")` | getCodeByName | `none` | R5 | convention | Well-formed name with no match. Check against the DTB |
| `getCodeByName("Sao Paulo", "XX")` | getCodeByName | error `invalid_argument` | R2 | convention | C-NORM-9 |
| `getCodeByName("", "SP")` | getCodeByName | error `invalid_input` | R5 | convention | C-NORM-8 |
| `getCodeByName("  sao   PAULO ", "sp")` | getCodeByName | São Paulo code in the DTB (pending) | R2, R3 | convention | No source gives the code yet. Filled in once the DTB is read |
| `getCodeByName("Sao Paulo", "RJ")` | getCodeByName | `none` if no municipality with that name exists in RJ (pending) | R4, R5 | convention | Pending the DTB |

No source we have gives a municipality code, so the examples that return a code are pending. No code is invented here.

## Open points

1. **No `official` label until the DTB is read.** `ibge-dtb-2025` is `cited` ("Files not parsed"), so no code has been checked. The catalog marks the municipality functions as pending.
2. **Name rules (R3, R4).** Open: which characters may a name have? Case, accents, spaces, hyphens, apostrophes and digits are not defined by any source. The R3 proposal covers only case, accents and spaces.
3. **Return type (R6).** Open: should the result be the code as text (the current proposal) or a `Record` carrying `ibgeCode` (C-NAME-5)? The kind table (section 1, `lookup`) says `Record \| none`, which conflicts with the proposal and with the convention.
4. **Same name twice in one UF.** Open: what happens when two municipalities share a name in one UF? We do not know whether this occurs. C-ERR-1 has no error kind for ambiguity. Options: return the first, raise an error, or return a list. Decide after the DTB is read.
5. **Anatel code column.** Open: is the Anatel `CO_MUNICIPIO` the 7-digit IBGE code? Only the `pgcn.zip` header has been read. `getCodeByName` does not use this column; `listByAreaCode` does. Confirm when the CSV is read.
6. **Alternative source.** Open: do the DTB, the localities API, or both feed `data.municipalities`? The `/estados/{UF}/municipios` route of the localities API returned 200 in JSON, but its content was not read. The catalog lists only `ibge-dtb-2025`.
7. **Examples with codes are pending.** Without the DTB read, no municipality code can go into the doc as a verified example.
8. **Data version.** DTB 2025 (published 30/03/2026) goes in as `dataVersion` (C-VER-3) once the file is read.
9. **Functions without rules.** `getByCode`, `list` and `listByAreaCode` have no rules in this doc yet.
10. **IBGE check digit.** A review reports that digit 7 is a check digit: weights 1,2,1,2,1,2 on digits 1-6, each product's digits summed, DV = (10 − total mod 10) mod 10. It matches 3550308 (São Paulo), 3304557 (Rio de Janeiro) and 5300108 (Brasília). No source has been read for it (candidates: the DTB documentation, the NF-e MOC). Unconfirmed. Open: should any function check it once a source is read?
