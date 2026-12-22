# Federative Units (`state`)

> Catalog (generated, do not edit): family `territory` · `state.getByIbgeCode` (official, read, no contract yet), `state.getCapital` (consensus, unconfirmed, no contract yet), `state.getCodeByName` (official, read, no contract yet), `state.getNameByCode` (official, read, no contract yet), `state.getRegions` (official, read, no contract yet), `state.getTimezone` (official, read, no contract yet), `state.list` (official, read, no contract yet), `state.listByRegion` (official, read, no contract yet)

> This PT-BR text is the normative one (C-DOC-1). It must carry the same rule ids as `rules.pt-br.md`. This English text is a translation.

## What it is

The federative units (UF) are the 26 states and the Federal District. Each UF has a 2-digit IBGE code, a 2-letter abbreviation, a name, a region and a capital. IBGE publishes the codes, abbreviations, names and regions. The time zone of each UF comes from federal law: Decree 2,784/1913, as amended by Law 12,876/2013. This function uses a fixed table. It does not query the internet.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `ibge-localidades-api` | IBGE locality API, endpoint `/estados` (archived JSON) | 1 | Fields `id`, `sigla`, `nome` and `regiao` (with `id`, `sigla`, `nome`) of each UF | read | A list of 27 rows. It has no capital and no time zone |
| `lei-12876-2013` | Law 12,876, of 30 October 2013 | 1 | Art. 1, which amends art. 2 of Decree 2,784/1913: items b, c and e | read | Gives the current zones. In force from the date the law sets |
| `decreto-2784-1913` | Decree 2,784, of 18 June 1913 (archived text, with the 2008 and 2013 wordings) | 1 | Art. 2, items a (Fernando de Noronha and Trindade) and d (repealed) | read | History, and the base of the four-zone structure. It decides no current value beyond what Law 12,876/2013 says |
| `lei-11662-2008` | Law 11,662, of 24 April 2008 | 1 | Art. 1, zone changes for Acre and part of Amazonas | read | Repealed by Law 12,876/2013 (art. 2). History only. It decides no value |
| `ibge-dtb-2025` | IBGE, Brazilian Territorial Division 2025 (municipality report, archived) | 1 | Rows of the 27 capital municipalities: 7-digit code and name | read | Confirms the capital names and codes. It has no capital flag |

What the sources do **not** settle: (a) which municipalities are capitals. The IBGE report has no capital flag, and no law we read defines it. (b) The line that splits Amazonas between the -04:00 and -05:00 zones: the law defines the line by municipalities, and the archive has no municipality table for that stretch. (c) Summer time: no source we read covers it.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `state.getByIbgeCode` | lookup | `(code: string) -> optional<Record>` | none | none (returns none) |
| `state.getNameByCode` | lookup | `(code: string) -> optional<string>` | none | none (returns none) |
| `state.getCodeByName` | lookup | `(name: string) -> optional<string>` | none | none (returns none) |
| `state.getCapital` | lookup | `(uf: string) -> string` | none | `invalid_argument` (field `uf`) |
| `state.getTimezone` | lookup | `(uf: string) -> string` | none | `invalid_argument` (field `uf`), `unsupported` (AM, DEC-118) |
| `state.list` | list | `() -> list<Record>` | none | none |
| `state.listByRegion` | list | `(region: string) -> list<Record>` | none | `invalid_argument` (field `region`) |
| `state.getRegions` | list | `() -> list<Record>` | none | none |

Records (the same field names in every language, after the contract is generated):

- `State`: `{ibgeCode, uf, name, region}`. `ibgeCode` is 2-digit text. `uf` is the abbreviation. `region` is the region abbreviation (`N`, `NE`, `SE`, `S`, `CO`).
- `Region`: `{code, name}`. Example: `{code: "N", name: "Norte"}`.

## Normalisation

- Codes (`getByIbgeCode`, `getNameByCode`): text. C-NORM-1 and C-NORM-2 apply. A code is 2 ASCII digits (`11` to `53`). Any other value has no row in the table (R4).
- UF (`getCapital`, `getTimezone`): C-NORM-9. Two ASCII letters, case-insensitive, trimmed. An abbreviation that is not one of the 27 is `invalid_argument`.
- Region (`listByRegion`): trim, and ASCII letters become upper case (C-NORM-5). A value other than `N`, `NE`, `SE`, `S` and `CO` is `invalid_argument`.
- Name (`getCodeByName`): trim (C-NORM-2), accent and case folding (C-NORM-10), and runs of ASCII spaces become one space, as in DEC-45 for municipalities. Exact equality with one of the 27 names after folding.
- Canonical form of a code: 2 digits, such as `35`. Canonical form of a UF: upper-case abbreviation, such as `SP`.

## Rules

| Id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `state.R1` | The 27 UFs (26 states and the DF) have an IBGE code, an abbreviation and a name as in the UF table below | list, getByIbgeCode, getNameByCode, getCodeByName, listByRegion | `ibge-localidades-api` (fields `id` and `sigla`) | official | read |
| `state.R2` | The name of each UF is the `nome` field of the IBGE API, with accents and title case | getNameByCode, getCodeByName, list, listByRegion | `ibge-localidades-api` (field `nome`) | official | read |
| `state.R3` | There are five regions: `N` (Norte), `NE` (Nordeste), `SE` (Sudeste), `S` (Sul) and `CO` (Centro-Oeste). Each UF belongs to one region | getRegions, listByRegion, list, getByIbgeCode | `ibge-localidades-api` (field `regiao`) | official | read |
| `state.R4` | A code that is not 2 digits, or that has no row in the table (for example `3`, `SP`, `99`), returns none. It never raises an error because of the key (C-NULL-1) | getByIbgeCode, getNameByCode | C-NULL-1 | convention | n/a |
| `state.R5` | An abbreviation that is not one of the 27 (after trim and case, C-NORM-9) raises `invalid_argument` with `field` = `uf` | getCapital, getTimezone | C-NORM-9; C-ERR-1 | convention | n/a |
| `state.R6` | A region that is not `N`, `NE`, `SE`, `S` or `CO` (after trim and case) raises `invalid_argument` with `field` = `region` | listByRegion | C-NORM-5; C-ERR-1 | convention | n/a |
| `state.R7` | Name search: exact equality after trim, accent and case folding, and with repeated spaces reduced to one. No partial match. No match returns none | getCodeByName | C-NORM-10; DEC-45 | convention | n/a |
| `state.R8` | Zone `-03:00`: DF, RS, SC, PR, SP, RJ, MG, ES, GO, TO, BA, SE, AL, PE, PB, RN, CE, PI, MA, PA and AP | getTimezone | `lei-12876-2013` (art. 1, item b) | official | read |
| `state.R9` | Zone `-04:00`: MT, MS, RO and RR. The part of AM east of the line in R11 is also `-04:00` | getTimezone | `lei-12876-2013` (art. 1, item c) | official | read |
| `state.R10` | Zone `-05:00`: AC. The part of AM west of the line in R11 is also `-05:00` | getTimezone | `lei-12876-2013` (art. 1, item e, points 1 and 2) | official | read |
| `state.R11` | AM has two zones, split by the line from Tabatinga to Porto Acre. With no municipality table for that stretch, `getTimezone("AM")` raises `unsupported` (DEC-118) | getTimezone | `lei-12876-2013` (art. 1, items c and e); DEC-118 | official | read |
| `state.R12` | `getTimezone` returns the Greenwich offset as text `-HH:MM`: `-03:00`, `-04:00` or `-05:00`. It is not an IANA zone name | getTimezone | C-SIG-2; DEC-118 | convention | n/a |
| `state.R13` | Each UF has the capital in the capital table below. The municipality names and codes are confirmed in DTB 2025. No source we read gives the capital flag | getCapital | `ibge-dtb-2025` (names and codes checked); capital flag: our reading | consensus | unconfirmed |

UF table (R1, R2, R3, R8 to R11). The zone is the Greenwich offset:

| Code | UF | Name | Region | Zone |
|---|---|---|---|---|
| 11 | RO | Rondônia | N | -04:00 |
| 12 | AC | Acre | N | -05:00 |
| 13 | AM | Amazonas | N | -04:00 and -05:00 (R11) |
| 14 | RR | Roraima | N | -04:00 |
| 15 | PA | Pará | N | -03:00 |
| 16 | AP | Amapá | N | -03:00 |
| 17 | TO | Tocantins | N | -03:00 |
| 21 | MA | Maranhão | NE | -03:00 |
| 22 | PI | Piauí | NE | -03:00 |
| 23 | CE | Ceará | NE | -03:00 |
| 24 | RN | Rio Grande do Norte | NE | -03:00 |
| 25 | PB | Paraíba | NE | -03:00 |
| 26 | PE | Pernambuco | NE | -03:00 |
| 27 | AL | Alagoas | NE | -03:00 |
| 28 | SE | Sergipe | NE | -03:00 |
| 29 | BA | Bahia | NE | -03:00 |
| 31 | MG | Minas Gerais | SE | -03:00 |
| 32 | ES | Espírito Santo | SE | -03:00 |
| 33 | RJ | Rio de Janeiro | SE | -03:00 |
| 35 | SP | São Paulo | SE | -03:00 |
| 41 | PR | Paraná | S | -03:00 |
| 42 | SC | Santa Catarina | S | -03:00 |
| 43 | RS | Rio Grande do Sul | S | -03:00 |
| 50 | MS | Mato Grosso do Sul | CO | -04:00 |
| 51 | MT | Mato Grosso | CO | -04:00 |
| 52 | GO | Goiás | CO | -03:00 |
| 53 | DF | Distrito Federal | CO | -03:00 |

Capital table (R13). The code is the municipality code in DTB 2025, with 7 digits, and it starts with the UF code:

| UF | Capital | Municipality code |
|---|---|---|
| RO | Porto Velho | 1100205 |
| AC | Rio Branco | 1200401 |
| AM | Manaus | 1302603 |
| RR | Boa Vista | 1400100 |
| PA | Belém | 1501402 |
| AP | Macapá | 1600303 |
| TO | Palmas | 1721000 |
| MA | São Luís | 2111300 |
| PI | Teresina | 2211001 |
| CE | Fortaleza | 2304400 |
| RN | Natal | 2408102 |
| PB | João Pessoa | 2507507 |
| PE | Recife | 2611606 |
| AL | Maceió | 2704302 |
| SE | Aracaju | 2800308 |
| BA | Salvador | 2927408 |
| MG | Belo Horizonte | 3106200 |
| ES | Vitória | 3205309 |
| RJ | Rio de Janeiro | 3304557 |
| SP | São Paulo | 3550308 |
| PR | Curitiba | 4106902 |
| SC | Florianópolis | 4205407 |
| RS | Porto Alegre | 4314902 |
| MS | Campo Grande | 5002704 |
| MT | Cuiabá | 5103403 |
| GO | Goiânia | 5208707 |
| DF | Brasília | 5300108 |

## Edge cases

- `"3"`, `"003"` and `"SP"` in `getByIbgeCode`: none (R4). `"SP"` is an abbreviation, not a code.
- `"sp"` in `getTimezone`: `"-03:00"`. Case does not matter for a UF (C-NORM-9).
- `"SE"` in `listByRegion` is the Sudeste region (MG, ES, RJ, SP). `"SE"` in `getTimezone` is the state of Sergipe (`-03:00`). The same abbreviation has two meanings, so the parameters have different names.
- `"AM"` in `getTimezone`: `unsupported` (R11, DEC-118). In `list` and `getCodeByName`, AM appears as usual, because those data do not depend on the zone.
- `""` in `getCodeByName`: none (R7). An empty name is not an error.
- `"  São   Paulo "` in `getCodeByName`: `"35"` (trim and repeated spaces, R7).
- `"Fernando de Noronha"` in `getCodeByName`: none. The archipelago is not a UF, and art. 2, item a, of the decree is not in the table (see Open points).
- `"XX"` in `getCapital`: `invalid_argument` (R5).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `35` | getByIbgeCode | `{ibgeCode: "35", uf: "SP", name: "São Paulo", region: "SE"}` | R1, R2, R3 | official | `ibge-localidades-api` |
| `99` | getByIbgeCode | none | R4 | convention | C-NULL-1 |
| `SP` | getByIbgeCode | none | R4 | convention | C-NULL-1 |
| `35` | getNameByCode | `"São Paulo"` | R2 | official | `ibge-localidades-api` |
| `Pará` | getCodeByName | `"15"` | R2, R7 | derived | exact name |
| `sao  paulo` | getCodeByName | `"35"` | R7 | derived | accent and case folding, spaces |
| `Par` | getCodeByName | none | R7 | derived | no partial match |
| `AC` | getTimezone | `"-05:00"` | R10, R12 | official | `lei-12876-2013`, art. 1, item e |
| `DF` | getTimezone | `"-03:00"` | R8 | official | `lei-12876-2013`, art. 1, item b |
| `MS` | getTimezone | `"-04:00"` | R9 | official | `lei-12876-2013`, art. 1, item c |
| `AM` | getTimezone | `unsupported` | R11 | convention | DEC-118 |
| `XX` | getTimezone | `invalid_argument` (uf) | R5 | convention | C-NORM-9 |
| `BA` | getCapital | `"Salvador"` | R13 | derived | capital table, code 2927408 |
| `CO` | listByRegion | MS, MT, GO, DF (in this order) | R6, R1 | derived | order by code (C-NULL-2) |
| `SE` | listByRegion | MG, ES, RJ, SP (in this order) | R3 | official | `ibge-localidades-api` (`regiao`) |
| (no input) | getRegions | CO, N, NE, S, SE, in this order | R3 | official | `ibge-localidades-api` (`regiao`) |

## Open points

1. **Capital** (R13). No source we read says a municipality is a capital. The names and codes are confirmed in DTB 2025. Next step: find a federal or IBGE text that names the capitals.
2. **Amazonas** (R11, DEC-118). To return the right zone for AM, the municipality table west of the Tabatinga to Porto Acre line is needed. Until then the function is `unsupported`.
3. **Fernando de Noronha** (art. 2, item a, of the decree, offset `-02:00`). The archipelago belongs to Pernambuco but is not in the UF table. This function does not model it.
4. **Summer time.** No source we read covers it, and the function does not model it. By our reading (not read), summer time is not in force. Next step: read the current federal rule.
5. **Law 11,662/2008.** Repealed by Law 12,876/2013. It stays in the contract as history only. No output depends on it.
