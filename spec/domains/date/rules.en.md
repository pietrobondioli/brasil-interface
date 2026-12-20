# Dates and holidays (`date`)

> Catalog (generated, do not edit): family `calendar` · `date.addBusinessDays` (pending), `date.convertToWords` (pending), `date.differenceInBusinessDays` (pending), `date.getHolidays` (pending), `date.isBusinessDay` (pending), `date.isHoliday` (pending), `date.subBusinessDays` (pending)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

Says whether a calendar day is a holiday in Brazil. There are two scopes. The national scope has nine fixed dates and Good Friday. The state scope applies per UF, and only for UFs with rows in the table. Municipal holidays are out (DEC-58). The function works on one calendar day: it does not read time or time zone.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `lei-662-1949` | Lei 662/1949, as amended by Lei 10.607/2002 | 1 | art. 1 | read | Seven fixed dates: 1/1, 21/4, 1/5, 7/9, 2/11, 15/11, 25/12 (art. 1 as worded by Lei 10.607/2002). Planalto text in `spec/evidence` |
| `lei-6802-1980` | Lei 6.802/1980 | 1 | art. 1 | read | 12/10 (Nossa Senhora Aparecida) |
| `lei-14759-2023` | Lei 14.759/2023 | 1 | art. 1, art. 2 | read | 20/11 (Consciência Negra) as a national holiday (art. 1). In force on publication (art. 2), DOU 22/12/2023, so the first 20/11 holiday is 2024 |
| `lei-9093-1995` | Lei 9.093/1995, art. 1 (I to III) and art. 2 | 1 | art. 1 I-III; art. 2 | read | Art. 1: civil holidays (federal law, state data magna, municipal centenary). Art. 2: up to four municipal religious holidays, Good Friday included. Cite the Planalto text, not the Senate copy. Open point 1 |
| `mgi-portaria-11460-2025` | Portaria MGI 11.460/2025 | 1 | via `dr-partc` C2 | cited | Federal calendar for 2026: holidays and optional points for federal administration. Text not read: the official gazette link is dead |
| `dr-partc` | Secondary research compilation (Dec 2026), Part C holidays | 2 | Part C | read | Cites the state laws, the STF rulings and the 2026 table. Each state row below has its own law |
| `stf-adi-7898`, `stf-adi-4820`, `stf-adi-3940` | ADI 7898 (RJ), ADI 4820 (AP), ADI 3940 (RO) | 1 | via `dr-partc` C3 | cited | The STF portal returned 403 to our client. No decision was read in full |

State laws have no ids in `sources.json`. The table names each one by its law, act or legislative portal.

What the sources do **not** settle:
- the effective date of Lei 11.002/2025 (RJ);
- whether Good Friday is a national holiday by law (R4);
- the consolidated text of most state laws.

Wrong citations, do not re-add:
- Lei 9.093/1995 art. 2 as the basis of a national holiday. That article covers municipal religious holidays.
- Lei 12.519/2011 for 20/11. It is "Dia Nacional", not a holiday.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `date.isHoliday` | predicate · **pending** | `(date: date, options?) -> bool` | `uf?: uf`. Without it, national scope (R8) | `invalid_argument` (unknown UF), `unsupported` (UF with a held row, R7). A bad date gives `false` (R2) |
| `date.isBusinessDay` | predicate · **pending** | `(date: date, options?) -> bool` | `uf?: uf` | as `isHoliday` |
| `date.addBusinessDays` | calendar · **pending** | `(date: date, n: int, options?) -> date` | `uf?: uf` | `invalid_input` (bad date), as `isHoliday` for `uf` |
| `date.subBusinessDays` | calendar · **pending** | `(date: date, n: int, options?) -> date` | `uf?: uf` | as `addBusinessDays` |
| `date.differenceInBusinessDays` | calendar · **pending** | `(start: date, end: date, options?) -> int` | `uf?: uf` | as `addBusinessDays` |
| `date.getHolidays` | list · **pending** | `(year: int, options?) -> list<Holiday>` (record not defined yet) | `uf?: uf` | as `isHoliday` for `uf` |
| `date.convertToWords` | convert · **pending** | not defined here | - | The catalog entry looks wrong (open point 7) |

`date` is an ISO string `YYYY-MM-DD` in every language (C-SIG-10, DEC-71). `uf` is an option, not a positional argument (C-SIG-9, DEC-72). Return types follow the kind table in section 1 of `conventions.md` (C-SIG). Signatures stay proposals while the doc is pending.

## Normalisation

- **Date:** one day of the Gregorian calendar as `YYYY-MM-DD`, with no time and no time zone (R1, C-SIG-10).
- **UF option:** two ASCII letters, case-insensitive, trimmed (C-NORM-9). Unknown UF: `invalid_argument`.
- No separators, no alphabet and no display mask. A date is not an identifier.
- Years: no source gives a range of years. Open point 2.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `date.R1` | The function checks one calendar day. Time and time zone do not count. The caller reduces the instant to the local day first | all | Convention (no source) | convention | - |
| `date.R2` | A string that is not a real date (`2026-02-30`, `2026-2-3`) is a bad value: the predicates return `false`, the other functions raise `invalid_input` | all functions with a date | C-SIG-1; C-SIG-10 | convention | - |
| `date.R3` | Fixed national holidays: 1/1, 21/4, 1/5, 7/9, 12/10, 2/11, 15/11, 20/11 and 25/12. National scope (no `uf`), and also with `uf` (R6) | isHoliday, isBusinessDay, getHolidays | `lei-662-1949` art. 1 (1/1, 21/4, 1/5, 7/9, 2/11, 15/11, 25/12); `lei-6802-1980` art. 1 (12/10); `lei-14759-2023` art. 1 (20/11, in force from 22/12/2023, art. 2) | official | read |
| `date.R4` | Good Friday is a national holiday: Easter minus 2 days. Basis: federal practice (MGI ordinances and day counting in the CPC), per `dr-partc` C1. No law read makes it a national holiday: `lei-9093-1995` art. 2 treats it as a municipal religious holiday. Open point 1 | isHoliday, isBusinessDay, getHolidays | `dr-partc` C1 and C2 (03/04/2026); `lei-9093-1995` art. 2 | consensus | cited |
| `date.R5` | Outside the national scope these are not holidays: Carnival (Monday and Tuesday), Ash Wednesday, Corpus Christi, the eve of Tiradentes, 24/12 and 31/12 afternoons, Dia do Servidor and other federal optional points. `isHoliday` without `uf` returns `false` for them | isHoliday | `dr-partc` C1 and C2; `mgi-portaria-11460-2025` (via `dr-partc`) | consensus | cited |
| `date.R6` | With `uf`, the answer is `true` if the date is a national holiday (R3, R4) or falls on a confirmed row of the UF. Otherwise `false`. Proposal: the UF scope includes the national one (open point 5) | isHoliday | DEC-57; C-SIG-9; `dr-partc` C3 | per row (see table) | cited |
| `date.R7` | A UF with a held row raises `unsupported` when passed as `uf`, for every date, national holidays included, because a predicate never raises because of the value (C-SIG-1). Held UFs today: ES, MS, RN, RS, RR, SE, TO (DEC-57) and AM, CE, PE (conflict rows, R9). Without `uf`, the national scope works | all functions with `uf` | DEC-57; DEC-70; C-ERR-1 | convention (DEC-57, DEC-70) | - |
| `date.R8` | Without `uf`, only the national scope applies. `uf` is an option (C-SIG-9) | all functions with `uf` | C-SIG-9; DEC-72 | convention | - |
| `date.R9` | Rows backed only by the secondary compilation (`dr-partc`, Tier 2) or by a text we could not fully read ship as `consensus` (DEC-57) and answer `true`. Rows where a text we read **contradicts** the secondary compilation (PE 06/03, CE 25/03, AM 08/12 as a state holiday) have the answer `unsupported` until the conflict is resolved (DEC-48), so their UF is held as a whole (R7). A UF with no row from any source (MT) answers national holidays only. `false` means "not a holiday in the shipped rows" | isHoliday | DEC-48; DEC-57 | convention | cited |
| `date.R10` | Municipal holidays are out. Example: 8/12 in Manaus. With `uf` = AM, every call raises `unsupported` while the AM conflict row is held (R7, R9) | isHoliday | DEC-58; Manaus municipal council database | convention | cited |
| `date.R11` | Easter by the anonymous Gregorian algorithm (Meeus/Jones/Butcher). Steps: a = year mod 19; b = year div 100; c = year mod 100; d = b div 4; e = b mod 4; f = (b + 8) div 25; g = (b - f + 1) div 3; h = (19a + b - d - g + 15) mod 30; i = c div 4; k = c mod 4; l = (32 + 2e + 2i - h - k) mod 7; m = (a + 11h + 22l) div 451; month = (h + l - 7m + 114) div 31; day = ((h + l - 7m + 114) mod 31) + 1 | Basis for R4, R12 | No source read. Matches 03/04/2026 and 04/06/2026 in `dr-partc` C2. Open point 8 | convention | unconfirmed |
| `date.R12` | Movable from Easter: Carnival (Tuesday) = Easter - 47 days; Ash Wednesday = Easter - 46; Corpus Christi = Easter + 60. Used only for the RJ rows (Carnival, Corpus Christi) and the MA row (Corpus Christi) | isHoliday (RJ and MA rows) | `dr-partc` C2 (17/02/2026 and 04/06/2026) | convention | cited |
| `date.R13` | SC: 25/11 moves to the following Sunday when it falls on a business day. In 2026, 25/11 is a Wednesday; the following Sunday is 29/11. Open point 9 | isHoliday (SC) | Lei 13.408/2005 ("transfers to Sunday") and Lei 18.531/2022 (consolidated text read); `dr-partc` C3 ("transfere automaticamente para o domingo subsequente") | consensus | cited |

### Holiday data table (DEC-73, DEC-74)

When this doc is written, the state table below and the national rules become one data table, one row per holiday rule:

| Column | Meaning |
|---|---|
| `uf` | A UF code, or `BR` for the national scope |
| `rule` | `MM-DD` for a fixed date, `easter+n` / `easter-n` for a movable one (R11, R12), or a named rule id for a special case (R13) |
| `validFrom`, `validUntil` | First and last day the row is in force (ISO dates, inclusive, either may be absent). Example: 20/11 `BR` from `2023-12-22` (Lei 14.759/2023 art. 2) |
| `answer` | `holiday`, `not_holiday` (explicit, e.g. AP 25/07 after ADI 4820) or `unsupported` (a held row: its UF raises `unsupported`, R7) |
| `source` | Source id and locator |
| `status` | `read`, `cited` or `unconfirmed` (C-PROV-2) |

A new law is a new row, not a code change. A date answers from the rows in force on that date (C-SIG-11).

### State table (state scope, R6 to R9)

Each row has its law or act and its status. "read" means we read the text (where access allowed). "cited" means only a secondary source cites the act; we have not read the text. "unconfirmed" means no text we read confirms it; under DEC-57 the row still ships as `consensus` when the secondary compilation lists it, except the three conflict rows in R9, which hold their UF. National holidays that also fall in the UF (20/11) appear for reference only: the national scope already covers them.

| UF | Date | Holiday | Law or act | Status | Source |
|---|---|---|---|---|---|
| AC | 23/01 | Dia do Evangélico | State law (number to check) | read (TLS not verified) | AC state law portal |
| AC | 08/03 | Dia da Mulher | same | read (TLS not verified) | AC state law portal |
| AC | 15/06 | Aniversário do Acre (data magna) | same | read (TLS not verified) | AC state law portal |
| AC | 17/11 | Tratado de Petrópolis | same | read (TLS not verified) | AC state law portal |
| AC | 05/09 | Dia da Amazônia | same | read (TLS not verified) | AC state law portal |
| AC | 20/01 | "Dia do Católico": wording unclear; `dr-partc` says 20/01 and another source 22/01 | Lei 3.137/2016 (cited in `dr-partc`) | unconfirmed | AC state law portal; `dr-partc` C3 |
| AL | 16/09 | Emancipação Política | SAPL norm 3117 | read | AL legislative database (SAPL) |
| AL | 24/06 | São João | SAPL norm 3363 | read | AL legislative database (SAPL) |
| AL | 29/06 | São Pedro | SAPL norm 3364 | read | AL legislative database (SAPL) |
| AL | 30/11 | Dia do Evangélico | Lei 7.530/2013 or 7.541/2013 (`dr-partc`) | unconfirmed | `dr-partc` C3 |
| AL | 08/12 | State optional point: not a holiday | `dr-partc` C3 | cited | - |
| AM | 05/09 | Elevação do Amazonas à Província | SAPL norm 8919 | read | AM legislative database (SAPL) |
| AM | 20/11 | Consciência Negra (also national) | SAPL norm 2873 | read | AM legislative database (SAPL) |
| AM | 08/12 | Imaculada Conceição: `dr-partc` lists it as state; the Manaus city council act is municipal (out under DEC-58) | - | unconfirmed | Manaus municipal council database; `dr-partc` C3 |
| AP | 19/03 | São José | Law with no number in the text we read | read | AP state law portal |
| AP | 20/11 | Consciência Negra (also national) | Law with no number in the text we read | read | AP state law portal |
| AP | 15/05 | Cabralzinho | Lei 2.213/2017 | read | AP state law portal (not in `dr-partc`) |
| AP | 05/10 | Criação do Estado (data magna) | not read | unconfirmed | `dr-partc` C3 |
| AP | 25/07 | NOT a holiday: São Tiago | STF ADI 4820 struck down Lei 1.696/2012; Lei 2.430/2019 keeps the date as commemorative | cited (ADI); read (Lei 2.430) | AP state law portal; `dr-partc` C3 |
| BA | 02/07 | Independência da Bahia | `dr-partc` cites Constituição art. 6 §3. The text of the Bahia Constitution we read has no holiday law | unconfirmed | `dr-partc` C3; Bahia state constitution (text read) |
| BA | 23 and 24/06 | Optional points: not holidays | `dr-partc` C3 | cited | - |
| CE | 25/03 | Abolição da Escravidão (data magna) | EC 73/2011, art. 18 (the text we read does not say holiday) | unconfirmed | CE state constitution (text read) |
| CE | 19/03 | São José | `dr-partc` says holiday (Constituição art. 18, sole paragraph) | unconfirmed | `dr-partc` C3 |
| CE | 15/08 | State optional point: not a holiday | `dr-partc` C3 | cited | - |
| DF | 21/04 | Fundação de Brasília | Lei Distrital 72/1989 (text read; the date is not in the excerpt) | cited | `dr-partc` C3; DF legal database (text read) |
| DF | 30/11 | Dia do Evangélico | Lei Distrital 963/1995 | read | DF legal database (read) |
| DF | Corpus Christi | Sources disagree | - | unconfirmed | `dr-partc` C3 |
| GO | - | No state civil holiday. Lei 20.756/2020 lists 19/03, 26/07 and 24/10 as optional points only | Lei 20.756/2020 (not read: the state page is script-only) | cited | `dr-partc` C3 |
| GO | 20/07/2026 | Date of the city of Goiás (moved once by Lei 10.935/2026) | Lei 10.935/2026 | read | GO state legislation database. Municipal: out (DEC-58), not a row |
| MA | 28/07 | Adesão do Maranhão à Independência | Lei 2.457/1964 (PDF, partial text) | read (partial) | MA state law PDF (partial text) |
| MA | 08/03 | Lei 12.800/2026 (PDF, partial text). Not in `dr-partc` | Lei 12.800/2026 | read (partial) | MA state law PDF (partial text) |
| MA | Corpus Christi | Lei 11.539/2021 (PDF, partial text). `dr-partc` says "validada pelo STF" (not checked) | Lei 11.539/2021 | read (partial) | MA state law PDF (partial text) |
| MA | 08/12 | Only in a blog (municipal) | - | unconfirmed (out, DEC-58) | `dr-partc` C3 |
| MG | 21/04 | Data Magna (same day as Tiradentes and the national holiday) | Law not found | unconfirmed | `dr-partc` C3 |
| MT | - | No confirmed holiday. Lei 7.879/2002 (20/11) not read (timeout). A blog says MT has no state holiday | Lei 7.879/2002 | unconfirmed | MT state legislation portal (timeout) |
| MS | - | On hold (DEC-57). Lead: 11/10, declared holiday (read; law number not read) | - | on hold | MS state legislation database (read) |
| PA | 15/08 | Adesão do Grão-Pará à Independência | Lei 5.999/1996 calls it "data magna" (text read does not say holiday) | unconfirmed | PA state law PDF (partial text); `dr-partc` C3 |
| PB | 05/08 | Fundação da Paraíba (data magna and civil holiday) | SAPL norm 11988 | read | PB legislative database (SAPL) |
| PE | 06/03 | Revolução Pernambucana | Lei 13.386/2007 (data magna with optional point) and Lei 16.241/2017 (calendar of commemorative dates). `dr-partc` says holiday | unconfirmed (conflict) | PE legislative portal (texts read); `dr-partc` C3 |
| PE | 24/06 | São João: a municipal holiday in many cities, not state | - | out (DEC-58) | `dr-partc` C3 |
| PI | 19/10 | Dia do Piauí (data magna) | SAPL norm 5849 | read | PI legislative database (SAPL) |
| PR | - | No state civil holiday. 19/12 is NOT a holiday | Lei 18.384/2014 (repeals Lei 4.658/1962) | read | PR state legislation portal (read) |
| RJ | 23/04 | São Jorge | Lei 5.198/2008 | read | RJ legislation database (ALERJ) |
| RJ | Carnival Tuesday (Easter - 47) | Carnival | Lei 5.243/2008 | read | RJ legislation database (ALERJ) |
| RJ | 20/11 | Consciência Negra (also national) | Lei 4.007/2002 | read | RJ legislation database (ALERJ) |
| RJ | Corpus Christi (Easter + 60) | Corpus Christi | Lei 11.002/2025. STF ADI 7898: constitutional (judged 22/06/2026, DJe 02/07/2026) | law read (TLS not verified); STF ADI 7898 (cited) | RJ legislation database (ALERJ); `dr-partc` C3 |
| SC | 11/08 | Criação da Capitania de SC (data magna) | Lei 12.906/2004 | read | SC legislation portal (read) |
| SC | 25/11 | Santa Catarina de Alexandria. On a business day, moves to the following Sunday (R13) | Lei 10.306/1996; Lei 13.408/2005; consolidated text Lei 18.531/2022 | read (text); transfer rule cited | SC legislation portal (texts read); `dr-partc` C3 |
| SP | 09/07 | Revolução Constitucionalista de 1932 | Lei 9.497/1997 (consolidated text up to Lei 17.264/2020) | read | SP legislation portal (read) |
| SP | 20/11 | Dia Estadual da Consciência Negra (also national) | Lei 17.746/2023 | read | SP legislation portal (read) |
| RN | - | On hold (DEC-57). Lead: 03/10, Lei 8.913/2006 (read) | - | on hold | RN state legislation PDF (read) |
| RS | - | On hold (DEC-57). Lead: 20/09, data magna (state constitution, text read; legal act unclear) | - | on hold | RS state constitution (text read) |
| RO | 04/01 | Criação do Estado (data magna and civil holiday) | SAPL norm 4958 | read | RO legislative database (SAPL) |
| RO | 18/06 | NOT a holiday (Dia do Evangélico) | STF ADI 3940 (March 2020) | cited | RO legislative database (SAPL); `dr-partc` C3 |
| RR | - | On hold (DEC-57). Lead: 05/10 (text not recovered) | - | on hold | RR state constitution (PDF) |
| SE | - | On hold (DEC-57). Lead: 08/07 (`dr-partc`, no law read) | - | on hold | `dr-partc` C3; SE state constitution (text read) |
| ES | - | On hold (DEC-57). Lead: Nossa Senhora da Penha, Lei 11.010/2019 (text read; date in the text) | Lei 11.010/2019 | on hold | ES legislation portal (text read) |
| TO | - | On hold (DEC-57). Leads: 18/03 (Lei 960/1998), 05/10 (Lei 098/1989), 08/09 (Lei 627/1993) | Laws listed | on hold | TO state law PDFs (read) |

All 27 UFs are in the table. For UFs on hold, the table records leads only, until the hold is lifted.

## Edge cases

- `isHoliday("2026-02-30")`: `false` (R2). `addBusinessDays("2026-02-30", 1)`: `invalid_input`.
- `isHoliday("2026-12-25")` without `uf`: `true` (R3).
- `isHoliday("2026-12-25", { uf: "SP" })`: `true` (R3, R6).
- `isHoliday("2026-04-03")` without `uf`: `true`. Good Friday, `consensus` (R4).
- `isHoliday("2026-02-17")` without `uf`: `false`. Carnival is a federal optional point (R5).
- `isHoliday("2026-02-17", { uf: "RJ" })`: `true`. Carnival Tuesday is a RJ state law (R6, Lei 5.243/2008 row).
- `isHoliday("2026-06-04")` without `uf`: `false` (R5). With `"RJ"`: `true` (R12, RJ row).
- `isHoliday("2026-10-30")` without `uf`: `false`. 2026 federal optional point (R5).
- `isHoliday("2026-07-25", { uf: "AP" })`: `false`. São Tiago is not a holiday (AP).
- `isHoliday("2026-06-18", { uf: "RO" })`: `false`. Dia do Evangélico is not a holiday in RO (ADI 3940, cited).
- `isHoliday("2026-12-19", { uf: "PR" })`: `false`. Lei 18.384/2014 (read).
- `isHoliday("2026-11-25", { uf: "SC" })`: `false`. 25/11/2026 is a Wednesday and moves to the following Sunday (R13).
- `isHoliday("2026-11-29", { uf: "SC" })`: the answer depends on open point 9.
- `isHoliday("2026-12-08", { uf: "AM" })`: `unsupported` (R7: AM is held by its R9 conflict row; `dr-partc` says state, the text we read is municipal). Municipal is out (R10).
- `isHoliday("2026-07-02", { uf: "BA" })`: `true`, `consensus` row backed by `dr-partc` (R9, DEC-57).
- `isHoliday("2026-03-19", { uf: "CE" })`: `unsupported` while the CE 25/03 conflict row holds CE (R7, R9).
- `isHoliday("2026-03-06", { uf: "PE" })`: `unsupported` (R7: PE is held by its R9 conflict row; the laws we read say data magna and optional point, `dr-partc` says holiday).
- `isHoliday("2026-07-08", { uf: "SE" })`: `unsupported` (R7, UF on hold).
- `isHoliday("2026-12-25", { uf: "ES" })`: `unsupported` (R7: the hold covers the whole UF, national holidays included).
- `isHoliday("2026-12-25", { uf: "sp" })`: counts as SP (C-NORM-9). `{ uf: "XX" }`: `invalid_argument` (unknown UF).

## Examples

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `2026-01-01` (no UF) | isHoliday | true | R3 | secondary | `dr-partc` C2 (Lei 662/1949 art. 1 in C1) |
| `2026-04-05` (Easter 2026) | computus | 2026-04-05 | R11 | derived | Algorithm; matches `dr-partc` C2 (03/04 and 04/06) |
| `2026-04-03` (no UF) | isHoliday | true | R4 | secondary | `dr-partc` C2 (Good Friday, 03/04/2026) |
| `2026-02-17` (no UF) | isHoliday | false | R5 | secondary | `dr-partc` C2 (optional point) |
| `2026-02-17` (RJ) | isHoliday | true | R6, R12 | official | Lei 5.243/2008 (RJ, text read) |
| `2026-06-04` (no UF) | isHoliday | false | R5 | secondary | `dr-partc` C2 (Corpus Christi, optional point) |
| `2026-06-04` (RJ) | isHoliday | true | R12 | secondary | ADI 7898 (cited); RJ legislation database (law read, TLS not verified) |
| `2026-10-30` (no UF) | isHoliday | false | R5 | secondary | `dr-partc` C2 (optional point, Portaria MGI 8.821/2026) |
| `2026-07-25` (AP) | isHoliday | false | AP row | secondary | ADI 4820 (cited); Lei 2.430/2019 (read) |
| `2026-06-18` (RO) | isHoliday | false | RO row | secondary | ADI 3940 (cited) |
| `2026-12-19` (PR) | isHoliday | false | PR row | official | Lei 18.384/2014 (read) |
| `2026-11-25` (SC) | isHoliday | false | R13 | derived | Wednesday. Moves to 29/11 (Sunday) |
| `2026-12-25` (SP) | isHoliday | true | R3, R6 | secondary | `dr-partc` C2 |
| `2026-12-25` (ES) | isHoliday | unsupported | R7 | convention | DEC-70: the hold covers the whole UF |
| `2026-02-30` | isHoliday | false | R2 | convention | C-SIG-1 |
| `2026-12-25` (XX) | isHoliday | invalid_argument | C-NORM-9 | convention | Unknown UF |

`secondary` cases come from the secondary compilation (`dr-partc` or the laws it cites). `official` cases come from a Tier 1 law text we read. `derived` cases were computed from the rules (R11, R13). No case relies on a partial text as its only source.

## Open points

1. **Good Friday.** DEC-57 treats it as a federal calendar date, by the practice of Lei 9.093/1995 art. 2. `dr-partc` C1 says art. 2 covers municipal religious holidays, Good Friday included. Only federal practice (MGI ordinances, CPC) supports it. R4 stays `consensus`. This conflicts with DEC-57. Open: is Good Friday a national holiday, and on which source?
2. **Effective dates.** Lei 14.759/2023 (20/11) is in force from its publication on 22/12/2023 (art. 2), so 20/11 is a national holiday from 2024. Lei 11.002/2025 (RJ, Corpus Christi) has no effective date in what we read. No source gives a range of years: the only annual calendar is 2026 (Portaria MGI 11.460/2025). Open: which range of years does the library cover? Needs the law texts.
3. **Date type per language.** Settled: an ISO string `YYYY-MM-DD` everywhere (C-SIG-10, DEC-71).
4. **Invalid date.** Settled: a date that does not exist is a bad value, `false` for predicates and `invalid_input` elsewhere (R2, DEC-70, DEC-71).
5. **Does the UF scope include the national one?** R6 says yes. No source says so. It comes from the catalog note: "state scope raises unsupported; national scope works". Open: confirm.
6. **Optional `uf`.** Settled: `uf` is an option, national scope when absent (C-SIG-9, DEC-72).
7. **`date.convertToWords` in the catalog.** It sits in the `date` domain, with the holiday sources and the note "DEC-60: our own words spec". It looks like a wrong entry. Currency words are in `currency`, number words in `number`. Not changed. Open: fix the catalog entry.
8. **Easter algorithm (R11).** No source read defines Easter. The algorithm is our choice. It matches the 2026 dates in `dr-partc` and the known Easter Sundays we checked as a sanity test. Open: is there a citable source or test vectors from an official document?
9. **SC 29/11.** The secondary compilation says 25/11 "transfers to Sunday". It does not say whether the Sunday shows as a holiday in `isHoliday`, or whether the move only affects business days. Open: which one?
10. **UFs with no confirmed row (R9).** BA, CE, MG, MT, PA and PE have no row confirmed by a text we read, and AC, AL, AM, AP and DF have unconfirmed dates. Following DEC-57, rows backed by the secondary compilation ship as `consensus`; the three conflict rows (DEC-48) hold AM, CE and PE as a whole under DEC-70. Resolving a conflict releases its UF.
11. **PE 06/03.** `dr-partc` says holiday (Lei 16.241/2017). The text we read of Lei 16.241/2017 is a calendar of commemorative dates, and Lei 13.386/2007 says data magna with an optional point. On what we read, it is not a holiday. It stays a conflict (R9). Open: is 06/03 a PE state holiday?
12. **Provenance of `isHoliday`.** Fixed in the catalog (DEC-49). C-PROV-1 gives the weakest provenance of the rules. With the state rows and Good Friday at `consensus`, the function is `consensus`.
13. **Lei 662/1949: status.** Settled: the Planalto text is read and vendored, so the source is `read`, as are Lei 6.802/1980, Lei 14.759/2023 and Lei 9.093/1995.
14. **State laws without ids.** State laws have no ids in `sources.json`. Open: give each a catalog id, so a row can move to `read` with an article locator.
15. **MA 08/03 and AC 20/01.** MA 08/03 (Lei 12.800/2026) comes from a partial PDF and is not in `dr-partc`. AC 20/01 has unclear wording and `dr-partc` disagrees. They stay out until the full text is read.
16. **Holds.** ES, MS, RN, RS, RR, SE and TO have leads in the table. None enters the engine while DEC-57 is in force.
