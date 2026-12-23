# Dates and holidays (`date`)

> Catalog (generated, do not edit): family `calendar` · `date.addBusinessDays` (consensus, cited), `date.convertToWords` (convention, no contract yet), `date.differenceInBusinessDays` (consensus, cited), `date.getHolidays` (consensus, cited), `date.isBusinessDay` (consensus, cited), `date.isHoliday` (consensus, cited), `date.subBusinessDays` (consensus, cited)
>
> PT-BR is normative (C-DOC-1). This file must carry the same rule ids as `rules.pt-br.md`.

## What it is

Says whether a calendar day is a holiday in Brazil. There are two scopes. The national scope applies across the country. The state scope applies per UF, and only for UFs with rows in the table. Municipal holidays are out (DEC-58). The function works on one calendar day: it does not read time or time zone. Holidays are a data table, one row per rule (R14). `getHolidays` lists the holidays of a year.

## Sources

| Id | Source | Tier | Locator | Status | Notes |
|---|---|---|---|---|---|
| `lei-662-1949` | Lei 662/1949, as amended by Lei 10.607/2002 | 1 | art. 1; art. 4 | read | Planalto text in `spec/evidence`. Fixed dates 1/1, 21/4, 1/5, 7/9, 2/11, 15/11, 25/12 (art. 1 as worded by Lei 10.607/2002). In force on publication (art. 4) |
| `lei-6802-1980` | Lei 6.802/1980 | 1 | art. 1 | read | 12/10 (Nossa Senhora Aparecida). Text in `spec/evidence` |
| `lei-14759-2023` | Lei 14.759/2023 | 1 | art. 1; art. 2 | read | 20/11 (Consciência Negra) as a national holiday (art. 1). In force on publication (art. 2), DOU 22/12/2023. The first national 20/11 is in 2024 |
| `lei-9093-1995` | Lei 9.093/1995, art. 1 (I to III) and art. 2 | 1 | art. 1 I-III; art. 2 | read | Art. 1: civil holidays. Art. 2: up to four municipal religious holidays, Good Friday included. Not a basis for a national holiday (open point 1) |
| `mgi-portaria-11460-2025` | Portaria MGI 11.460/2025 | 1 | art. 1; art. 2; art. 5 IV | read | Federal calendar for 2026 (DOU 30/12/2025, Seção 1, p. 59; `spec/evidence`). Lists the 9 fixed national holidays and Paixão de Cristo (03/04) as `(feriado nacional)`, plus optional points (incl. 16/02, 05/06 and Public Servants Day on 28/10, art. 1 XIII). Federal administrative act (not a law); art. 2 observes state *data magna* and art. 5 IV bars other state-decreed holidays. |
| `dr-partc` | Secondary research compilation (Dec 2026), Part C | 2 | C1, C2, C3 | read | Cites the state laws, the STF rulings and the 2026 table. Tier 2: a pointer, not proof of a law |
| `stf-adi-7898`, `stf-adi-4820`, `stf-adi-3940` | ADI 7898 (RJ), ADI 4820 (AP), ADI 3940 (RO) | 1 | rulings / case page | read | Texts read 2026-12-21 (`spec/evidence`). **ADI 7898** (full acórdão): upholds Lei 11.002/2025 (RJ, Corpus Christi; ementa typo says 2015); art. 1 says "primeira quinta-feira após decorridos sessenta dias do Domingo de Páscoa" and art. 2 in force on publication (publication date missing). Does not mention Carnival (Lei 5.243/2008). **ADI 4820** (20/09/2018, unanimous): strikes down Lei 1.696/2012 (AP, 25/07 Dia de São Tiago); does not mention Lei 2.430/2019. **ADI 3940** (20/03/2020, case page): strikes down Lei 1.026/2001 (RO), without stating what the law instituted or naming 18/06 or Dia do Evangélico. |

State laws have no ids in `sources.json` (open point 6). The `source` column of the holiday table names the law, and `dr-partc` where the compilation lists it.

No state law text is in `spec/evidence` (DEC-75). So the status of a state row is `cited` or `unconfirmed`, never `read`. Earlier readings of state portals and PDFs are not evidence in this repository until the texts are in `spec/evidence` (open point 6).

What the sources do **not** settle:
- the effective date of Lei 11.002/2025 (RJ), open point 8;
- whether Good Friday is a national holiday by law (R4), open point 1;
- the text of the state laws (none is in `spec/evidence`);
- the year of publication of the state 20/11 laws (AM, AP, RJ, SP), open point 7.

Wrong citations, do not re-add:
- Lei 9.093/1995 art. 2 as the basis of a national holiday. That article covers municipal religious holidays.
- Lei 12.519/2011 for 20/11. It is "Dia Nacional", not a holiday.

## Functions

| Spec id | Kind | Signature (canonical) | Options | Errors |
|---|---|---|---|---|
| `date.isHoliday` | predicate | `(date: date, options?) -> bool` | `uf?: uf`. Without it, national scope (R8) | `invalid_argument` (unknown UF or option), `unsupported` (UF on hold, R7). A bad date gives `false` (R2) |
| `date.getHolidays` | list | `(year: int, options?) -> list<Holiday>` | `uf?: uf`. Without it, national scope (R8) | `invalid_argument` (year outside 1 to 9999, R16; unknown UF or option), `unsupported` (UF on hold, R7) |
| `date.isBusinessDay` | predicate | `(date: date, options?) -> bool` | `uf?: uf` | as `isHoliday`; a bad date gives `false` (C-SIG-1, DEC-260) |
| `date.addBusinessDays` | calendar | `(date: date, n: int, options?) -> date` | `uf?: uf` | `invalid_input` (bad date); `invalid_argument` (`n` negative, R18); `out_of_range` (R18); for `uf`, as `isHoliday` |
| `date.subBusinessDays` | calendar | `(date: date, n: int, options?) -> date` | `uf?: uf` | as `addBusinessDays` (R19) |
| `date.differenceInBusinessDays` | calendar | `(startDate: date, endDate: date, options?) -> int` | `uf?: uf` | `invalid_input` (bad date); for `uf`, as `isHoliday` (R20) |
| `date.convertToWords` | convert | `(value: string) -> string` | - | `invalid_input` (R21). Built on `number.convertToWords` (R22); DEC-146, DEC-154 |

`date` is an ISO string `YYYY-MM-DD` in every language (C-SIG-10, DEC-71). `uf` is an option, not a positional argument (C-SIG-9, DEC-72). Return types follow the kind table in section 1 of `conventions.md` (C-SIG).

The `Holiday` record (R15), the item type of `getHolidays`:

| Field | Type | Meaning |
|---|---|---|
| `date` | `date` | The holiday's day, `YYYY-MM-DD` |
| `name` | `string` | The holiday's name, in Portuguese (the `name` column of the table) |
| `scope` | `string` | `BR` for a national holiday, or the UF code (`SP`) |

With `uf`, `getHolidays` returns the national ones (`scope` `BR`) and the UF's own (`scope` the UF). For a UF on hold it raises `unsupported` for any year (R7). Without `uf`, only the national ones.

`isHoliday` and `getHolidays` take no `asOf` (C-SIG-11, DEC-74). `isHoliday` takes a date, and `getHolidays` takes a year. Each holiday is checked on its own date against `validFrom` and `validUntil` (R14). An `asOf` would change the result only if someone wanted the list "as it stood" on a query date other than the holiday's date. No use case here asks for that. If one does, it becomes a new option, with a DEC.

## Normalisation

- **Date:** one day of the Gregorian calendar as `YYYY-MM-DD`, with no time and no time zone (R1, C-SIG-10). A form with a time (`2026-12-25T00:00`) is not a date: a bad value (R2).
- **UF:** two ASCII letters, case-insensitive, trimmed (C-NORM-2, C-NORM-9). Unknown UF: `invalid_argument`.
- **Year (`getHolidays`):** an integer from 1 to 9999 (R16). Outside that: `invalid_argument`.
- No separators, no alphabet and no display mask. A date is not an identifier.

## Rules

| Rule id | Statement | Applies to | Source (id + locator) | Provenance | Status |
|---|---|---|---|---|---|
| `date.R1` | The function checks one calendar day. Time and time zone do not count. The caller reduces the instant to the local day first | all functions with a date | DEC-150 | convention | - |
| `date.R2` | A string that is not a real date (`2026-02-30`, `2026-2-3`, `2026-12-25T00:00`) is a bad value: `isHoliday` and `isBusinessDay` return `false`; the other functions with a date raise `invalid_input` | isHoliday, isBusinessDay; other functions with a date | C-SIG-1; C-SIG-10 | convention | - |
| `date.R3` | Fixed national holidays: 1/1, 21/4, 1/5, 7/9, 12/10, 2/11, 15/11, 20/11 and 25/12. National scope (no `uf`), and also with `uf` (R6). 20/11 applies from 2023-12-22 (R14) | isHoliday, getHolidays (and isBusinessDay, addBusinessDays, subBusinessDays, differenceInBusinessDays) | `lei-662-1949` art. 1 (1/1, 21/4, 1/5, 7/9, 2/11, 15/11, 25/12; as worded by Lei 10.607/2002); `lei-6802-1980` art. 1 (12/10); `lei-14759-2023` art. 1 (20/11) and art. 2 (in force) | official | read |
| `date.R4` | Good Friday is a national holiday: Easter minus 2 days. Basis: federal practice (the 2026 calendar of Portaria MGI 11.460/2025 art. 1 V and day counting in the CPC), per `dr-partc` C1 and C2. The portaria is an administrative act, not a law: `lei-9093-1995` art. 2 treats it as a municipal religious holiday. Pending decision (open point 1) | isHoliday, getHolidays (and isBusinessDay, addBusinessDays, subBusinessDays, differenceInBusinessDays) | `mgi-portaria-11460-2025` art. 1 V (`read`); `dr-partc` C1 and C2 (03/04/2026); `lei-9093-1995` art. 2 (to the contrary) | consensus | cited |
| `date.R5` | Not holidays at the national scope: Carnival (16/02 and 17/02 in 2026), Ash Wednesday (18/02, until 14h), the eve of Tiradentes (20/04), Corpus Christi (04/06), post-Corpus Christi (05/06 in 2026), federal Public Servants Day (28/10 in 2026), 24/12 and 31/12 (after 13h) and other federal optional points. `isHoliday` without `uf` returns `false` for them | isHoliday, getHolidays | `mgi-portaria-11460-2025` art. 1 II-IV, VI, IX-X, XIII, XVII, XIX (`read`); `dr-partc` C1 and C2 | consensus | cited |
| `date.R6` | With `uf`, the answer is `true` if the date is a national holiday (R3, R4) or falls on a holiday row of the UF in force on that date. Otherwise `false`. The UF scope includes the national one (open point 2, pending decision) | isHoliday, getHolidays | DEC-57; C-SIG-9; `dr-partc` C3 (state rows) | consensus | cited |
| `date.R7` | A UF on hold raises `unsupported` when passed as `uf`, for every date, national holidays included. The UF check comes before the date: `isHoliday("2026-02-30", { uf: "ES" })` raises `unsupported`, not `false` (C-SIG-1). UFs on hold: ES, MS, RN, RS, RR, SE, TO (DEC-57) and AM, CE, PE (conflict rows, R9). Without `uf`, the national scope works | all functions with `uf` | DEC-57; DEC-70; C-ERR-1 | convention | - |
| `date.R8` | Without `uf`, only the national scope applies. `uf` is an option (C-SIG-9) | all functions with `uf` | C-SIG-9; DEC-72 | convention | - |
| `date.R9` | A row only the secondary compilation supports (`dr-partc`) ships as `consensus` and answers `true` (DEC-57). A row that a text we read **contradicts** (PE 06/03, CE 25/03, AM 08/12 as a state holiday) answers `unsupported` until the conflict is resolved (DEC-48), and its UF is held as a whole (R7). GO and MT have no state holiday row: they answer national holidays only. `false` means "not a holiday in the published rows" | isHoliday, getHolidays | DEC-48; DEC-57 | convention | cited |
| `date.R10` | Municipal holidays are out. Examples: 8/12 in Manaus, 24/06 in Pernambuco. With `uf` = AM, every call raises `unsupported` while the AM 08/12 conflict row is on hold (R7, R9) | isHoliday, getHolidays | DEC-58; Manaus city council act (municipal) | convention | cited |
| `date.R11` | Easter by the anonymous Gregorian algorithm (Meeus/Jones/Butcher). Steps: a = year mod 19; b = year div 100; c = year mod 100; d = b div 4; e = b mod 4; f = (b + 8) div 25; g = (b - f + 1) div 3; h = (19a + b - d - g + 15) mod 30; i = c div 4; k = c mod 4; l = (32 + 2e + 2i - h - k) mod 7; m = (a + 11h + 22l) div 451; month = (h + l - 7m + 114) div 31; day = ((h + l - 7m + 114) mod 31) + 1 | isHoliday, getHolidays (basis of R4 and R12; `easter` rows) | Convention (no source read). Matches 03/04/2026 and 04/06/2026 in the compilation, C2, and the Easter Sundays of 2024 to 2027 (cases). Open point 9 | convention | unconfirmed |
| `date.R12` | Movable from Easter: Carnival (Tuesday) = Easter - 47 days; Ash Wednesday = Easter - 46; Corpus Christi = Easter + 60. Used only for the RJ rows (Carnival, Corpus Christi) and the MA row (Corpus Christi). Note (RJ): Lei 11.002/2025 as quoted in ADI 7898 says "primeira quinta-feira após decorridos sessenta dias do Domingo de Páscoa" — reading this as Easter + 60 (4 June 2026) or Easter + 67 (11 June 2026) needs a decision (open point 8) | isHoliday, getHolidays (RJ and MA rows) | `dr-partc` C2 (17/02/2026 and 04/06/2026); `dr-partc` C3 (RJ, MA); `stf-adi-7898` (`read`) | convention | cited |
| `date.R13` | SC: 25/11 is a holiday. If it falls Monday to Friday, it moves to the following Sunday: that Sunday is the holiday, and 25/11 is not. If it falls on a Saturday or Sunday, it stays on that day. In 2026, 25/11 is a Wednesday and the holiday is 29/11. Pending decision (open point 3) | isHoliday, getHolidays (SC) | Lei 10.306/1996; Lei 13.408/2005; Lei 18.531/2022 (transfer); `dr-partc` C3 ("transfere automaticamente para o domingo subsequente") | consensus | cited |
| `date.R14` | Holiday table: each row has `uf` (or `BR`), `rule`, `validFrom`, `validUntil`, `answer`, `name`, `source` and `status`. A date answers from the rows in force on that date (both limits inclusive; absent = no limit). A `not_holiday` row does not change the result (it gives `false`, like no row). An `unsupported` row puts its UF on hold (R7). There is no `asOf` (C-SIG-11) | isHoliday, getHolidays | DEC-73; DEC-74; C-SIG-11; `lei-14759-2023` art. 2 (the 20/11 start) | convention | - |
| `date.R15` | `getHolidays(year, { uf })` returns `list<Holiday>`, one record per `holiday` row with a date in the year and in force on that date. `Holiday` = `{ date, name, scope }` (see Functions). With `uf`, the national (`BR`) and the UF's own are included. Order: by `date`, then by `scope`, then by `name` in string order (C-NULL-2) | getHolidays | C-NULL-2; DEC-74 | convention | - |
| `date.R16` | A year is an integer from 1 to 9999. Outside that, `getHolidays` raises `invalid_argument`, after the options are checked: `getHolidays(0, { uf: "ES" })` raises `unsupported` (R7, C-SIG-12). The data has no lower limit: a row without `validFrom` applies in any year. Pending decision (open point 4) | getHolidays | C-SIG-10 (four-digit year); DEC-74 | convention | - |
| `date.R17` | A business day is a day from Monday to Friday that is not a holiday in the scope: with `uf`, R6; without it, R8. Saturday and Sunday are never business days. A bad date gives `false` in isBusinessDay (C-SIG-1, DEC-260); the other functions follow R2 (DEC-262: no trim) | isBusinessDay, addBusinessDays, subBusinessDays, differenceInBusinessDays | DEC-142; `dr-partc` C1 (CPC business-day counting, Tier 2 pointer; the CPC is not in `spec/evidence`) | convention | - |
| `date.R18` | `addBusinessDays(date, n)` returns the n-th business day strictly after `date`. With `n` = 0 it returns `date` unchanged, whatever its weekday. A negative `n` raises `invalid_argument`. A result before 0001-01-01 or after 9999-12-31 raises `out_of_range` | addBusinessDays | DEC-142; R17 | convention | - |
| `date.R19` | `subBusinessDays(date, n)` returns the n-th business day strictly before `date`, with the same limits and errors as R18 | subBusinessDays | DEC-142; R17 | convention | - |
| `date.R20` | `differenceInBusinessDays(startDate, endDate)` counts the business days d with `startDate` < d ≤ `endDate`. If `endDate` is before `startDate`, the result is the negative of the count of business days d with `endDate` < d ≤ `startDate`. Equal dates give 0. Round trip (C-SIG-3): `differenceInBusinessDays(d, addBusinessDays(d, n))` = n for n ≥ 0 | differenceInBusinessDays | DEC-142; R17, R18 | convention | - |
| `date.R21` | `convertToWords(value)` takes an ISO date `YYYY-MM-DD` that exists (C-SIG-10). Any other value raises `invalid_input`, including an impossible date such as `2024-04-31`, a value not zero-padded such as `2024-2-3`, and a year outside 1 to 9999 (R16) | convertToWords | C-SIG-10 | convention | - |
| `date.R22` | The result is `<day> de <month> de <year>`, in lower case. The day is "primeiro" for 1 and otherwise `number.convertToWords` of the day (number R4 to R9, masculine). The month is its lower-case name, janeiro to dezembro. The year is `number.convertToWords` of the year, so 2024 is "dois mil e vinte e quatro". The form is our own convention (DEC-154): the first day takes the ordinal and every other number is a cardinal. No outside source is cited for it | convertToWords | `number.convertToWords`, DEC-154 | convention | - |

R1 (`docOnly`: no input exercises it) has no case in `contract.json`, and neither do R21 and R22 (`date.convertToWords`; its cases come with its implementation).

## Holiday data table (DEC-73, DEC-74, R14)

One row per holiday rule. Each row says on which day (`rule`) and in which UF (`uf`) it applies, and what the answer is. The table is the source of the data: `contract.json` carries the same table in `data.holidays`.

| Column | Meaning |
|---|---|
| `uf` | A UF code, or `BR` for the national scope |
| `rule` | `MM-DD` for a fixed date; `easter+n` / `easter-n` for a movable one (R11, R12); `date.R13` for a special rule (SC); `hold` for a UF on hold with no date |
| `validFrom`, `validUntil` | First and last day in force (ISO, inclusive; `-` here and `null` in the contract mean absent = no limit). Example: 20/11 `BR` from `2023-12-22` (Lei 14.759/2023 art. 2) |
| `answer` | `holiday`; `not_holiday` (explicit: an optional point, or a date a law denies); `unsupported` (a held row: the whole UF raises `unsupported`, R7) |
| `name` | The holiday's name in Portuguese (a proper name). `-` (`null` in the contract) where there is no name (a held row with no name) |
| `source` | A `sources.json` id with a locator (`lei-662-1949 art. 1`), or the name of a state law (no id, open point 6), with `dr-partc` C3 when the compilation lists it |
| `status` | `read`, `cited` or `unconfirmed` (C-PROV-2). `read` only for text in `spec/evidence` |

A new law is a new row, not a code change. A date answers from the rows in force on that date (C-SIG-11).

<!-- TABELA_DE_FERIADOS -->

| uf | rule | validFrom | validUntil | answer | name | source | status |
|---|---|---|---|---|---|---|---|
| BR | 01-01 | - | - | holiday | Confraternização Universal | lei-662-1949 art. 1 | read |
| BR | easter-2 | - | - | holiday | Sexta-feira Santa | dr-partc C1, C2 | cited |
| BR | 04-21 | - | - | holiday | Tiradentes | lei-662-1949 art. 1 | read |
| BR | 05-01 | - | - | holiday | Dia do Trabalho | lei-662-1949 art. 1 | read |
| BR | 09-07 | - | - | holiday | Independência do Brasil | lei-662-1949 art. 1 | read |
| BR | 10-12 | - | - | holiday | Nossa Senhora Aparecida | lei-6802-1980 art. 1 | read |
| BR | 11-02 | - | - | holiday | Finados | lei-662-1949 art. 1 | read |
| BR | 11-15 | - | - | holiday | Proclamação da República | lei-662-1949 art. 1 | read |
| BR | 11-20 | 2023-12-22 | - | holiday | Dia Nacional de Zumbi e da Consciência Negra | lei-14759-2023 art. 1 e art. 2 | read |
| BR | 12-25 | - | - | holiday | Natal | lei-662-1949 art. 1 | read |
| AC | 01-23 | - | - | holiday | Dia do Evangélico | lei estadual (número a conferir); dr-partc C3 | cited |
| AC | 03-08 | - | - | holiday | Dia da Mulher | lei estadual (número a conferir); dr-partc C3 | cited |
| AC | 06-15 | - | - | holiday | Aniversário do Acre | lei estadual (número a conferir); dr-partc C3 | cited |
| AC | 11-17 | - | - | holiday | Tratado de Petrópolis | lei estadual (número a conferir); dr-partc C3 | cited |
| AC | 09-05 | - | - | holiday | Dia da Amazônia | lei estadual (número a conferir); dr-partc C3 | cited |
| AL | 09-16 | - | - | holiday | Emancipação Política | Norma SAPL 3117; dr-partc C3 | cited |
| AL | 06-24 | - | - | holiday | São João | Norma SAPL 3363; dr-partc C3 | cited |
| AL | 06-29 | - | - | holiday | São Pedro | Norma SAPL 3364; dr-partc C3 | cited |
| AL | 11-30 | - | - | holiday | Dia do Evangélico | Lei 7.530/2013 ou 7.541/2013; dr-partc C3 | unconfirmed |
| AL | 12-08 | - | - | not_holiday | Ponto facultativo estadual | dr-partc C3 | cited |
| AM | 09-05 | - | - | holiday | Elevação do Amazonas à Província | Norma SAPL 8919; dr-partc C3 | cited |
| AM | 12-08 | - | - | unsupported | Imaculada Conceição | dr-partc C3; ato da Câmara de Manaus (municipal, DEC-58) | unconfirmed |
| AP | 03-19 | - | - | holiday | São José | lei estadual (número ausente no texto); dr-partc C3 | cited |
| AP | 10-05 | - | - | holiday | Criação do Estado | dr-partc C3 | unconfirmed |
| AP | 07-25 | - | - | not_holiday | São Tiago (não é feriado) | STF ADI 4820 (read: Lei 1.696/2012 inconstitucional); Lei 2.430/2019 (não consta na ADI) | cited |
| BA | 07-02 | - | - | holiday | Independência da Bahia | Constituição estadual, art. 6 §3; dr-partc C3 | unconfirmed |
| BA | 06-23 | - | - | not_holiday | Ponto facultativo estadual | dr-partc C3 | cited |
| BA | 06-24 | - | - | not_holiday | Ponto facultativo estadual | dr-partc C3 | cited |
| CE | 03-25 | - | - | unsupported | Abolição da Escravidão | EC 73/2011 art. 18; dr-partc C3 | unconfirmed |
| CE | 03-19 | - | - | holiday | São José | Constituição estadual, art. 18 par. único; dr-partc C3 | unconfirmed |
| CE | 08-15 | - | - | not_holiday | Ponto facultativo estadual | dr-partc C3 | cited |
| DF | 04-21 | - | - | holiday | Fundação de Brasília | Lei Distrital 72/1989; dr-partc C3 | cited |
| DF | 11-30 | - | - | holiday | Dia do Evangélico | Lei Distrital 963/1995; dr-partc C3 | cited |
| ES | hold | - | - | unsupported | Nossa Senhora da Penha | Lei 11.010/2019 (lead, data não confirmada) | unconfirmed |
| MA | 07-28 | - | - | holiday | Adesão do Maranhão à Independência | Lei 2.457/1964; dr-partc C3 | cited |
| MA | easter+60 | - | - | holiday | Corpus Christi | Lei 11.539/2021; dr-partc C3 | cited |
| MG | 04-21 | - | - | holiday | Data Magna de Minas Gerais | dr-partc C3 (lei não encontrada) | unconfirmed |
| MS | 10-11 | - | - | unsupported | Criação do Estado de Mato Grosso do Sul | dr-partc C3 (número da lei não consta) | cited |
| PA | 08-15 | - | - | holiday | Adesão do Grão-Pará à Independência | Lei 5.999/1996; dr-partc C3 | unconfirmed |
| PB | 08-05 | - | - | holiday | Fundação da Paraíba | Norma SAPL 11988; dr-partc C3 | cited |
| PE | 03-06 | - | - | unsupported | Revolução Pernambucana | Lei 13.386/2007 e Lei 16.241/2017; dr-partc C3 | unconfirmed |
| PI | 10-19 | - | - | holiday | Dia do Piauí | Norma SAPL 5849; dr-partc C3 | cited |
| PR | 12-19 | - | - | not_holiday | Dia 19 de dezembro (não é feriado) | Lei 18.384/2014 art. 1; dr-partc C3 | cited |
| RJ | 04-23 | - | - | holiday | São Jorge | Lei 5.198/2008; dr-partc C3 | cited |
| RJ | easter-47 | - | - | holiday | Carnaval (terça-feira) | Lei 5.243/2008 (não consta em ADI 7898); dr-partc C3 | cited |
| RJ | easter+60 | - | - | holiday | Corpus Christi | Lei 11.002/2025 (ementa da ADI grafa 2015; vigência na publicação, data não lida); STF ADI 7898 (read; texto diz primeira quinta após 60 dias); dr-partc C3 | cited |
| RN | 10-03 | - | - | unsupported | Mártires de Cunhaú e Uruaçu | Lei 8.913/2006 (lead); dr-partc C3 | cited |
| RS | 09-20 | - | - | unsupported | Revolução Farroupilha | Constituição estadual (lead); dr-partc C3 | cited |
| RO | 01-04 | - | - | holiday | Criação do Estado de Rondônia | Norma SAPL 4958; dr-partc C3 | cited |
| RO | 06-18 | - | - | not_holiday | Dia do Evangélico (não é feriado) | STF ADI 3940 (read: inconstitucional Lei 1.026/2001, sem nomear 18/06 nem Dia do Evangélico); dr-partc C3 | cited |
| RR | 10-05 | - | - | unsupported | Criação do Estado de Roraima | Constituição estadual (lead, número não recuperado); dr-partc C3 | unconfirmed |
| SC | 08-11 | - | - | holiday | Criação da Capitania de Santa Catarina | Lei 12.906/2004; dr-partc C3 | cited |
| SC | date.R13 | - | - | holiday | Dia de Santa Catarina de Alexandria | Lei 10.306/1996; Lei 13.408/2005; Lei 18.531/2022; dr-partc C3 | cited |
| SE | 07-08 | - | - | unsupported | Emancipação Política de Sergipe | dr-partc C3 (lei não lida) | unconfirmed |
| SP | 07-09 | - | - | holiday | Revolução Constitucionalista de 1932 | Lei 9.497/1997; dr-partc C3 | cited |
| TO | 05-10 | - | - | unsupported | Criação do Estado do Tocantins | Lei 098/1989 (lead); dr-partc C3 | cited |
| TO | 09-08 | - | - | unsupported | Nossa Senhora da Natividade | Lei 627/1993 (lead); dr-partc C3 (só blog) | unconfirmed |
| TO | 03-18 | - | - | unsupported | - | Lei 960/1998 (lead, não confirmada) | unconfirmed |

<!-- /TABELA_DE_FERIADOS -->

Notes on the table:
- **Optional points** (for example federal Carnival, federal Corpus Christi, 24/12 afternoon) are not rows: they are not holidays, and `isHoliday` gives `false` (R5).
- **`not_holiday` rows** record a date someone could take for a holiday: 08/12 in AL, 25/07 in AP (ADI 4820), 19/12 in PR (Lei 18.384/2014), 18/06 in RO (ADI 3940). They do not change the answer, which is already `false`.
- **GO and MT** have no state holiday row. GO: Lei 20.756/2020 lists 19/03, 26/07 and 24/10 as optional points only. MT: Lei 7.879/2002 was not read (open point 6).
- **20/11 in the UFs** (AM, AP, RJ, SP): the national holiday already covers the date from 2024. The state 20/11 rows are not UF rows (open point 7).
- **Same day, two scopes:** MG and DF have a state holiday on 21/04, which is also the national one (Tiradentes). Both are kept: `getHolidays` lists both rows, with `scope` `BR` and with the UF (open point 5).

Rows left out of the table (no row; the UF answers as the other rows do):
- **AC 20/01** ("Dia do Católico"): `dr-partc` gives 20/01 and another source 22/01. Out until the date is confirmed (open point 7).
- **DF Corpus Christi:** sources disagree. Out (open point 7).
- **MA 08/03** (Lei 12.800/2026): only in a partial PDF, not in `dr-partc`. Out until the full text is read (open point 7).
- **AP 15/05** (Cabralzinho, Lei 2.213/2017): not in `dr-partc`, and the text is not in `spec/evidence`. Out (open point 7).
- **Municipal** (DEC-58): MA 08/12 (blog only), PE 24/06 (São João, a municipal holiday in many cities), GO 20/07/2026 (the day of the city of Goiás, moved by Lei 10.935/2026). Out. AM 08/12 is the only municipal item that enters the table, as an `unsupported` conflict row (R9).

## Edge cases

- `isHoliday("2026-02-30")`: `false` (R2). `isHoliday("2026-2-3")`: `false` (R2). `isHoliday("2026-12-25T00:00")`: `false` (R1, R2).
- `isHoliday("2026-12-25")` without `uf`: `true` (R3, R8).
- `isHoliday("2026-12-25", { uf: "SP" })`: `true` (R3, R6). `{ uf: "sp" }` and `{ uf: " SP " }` count as SP (C-NORM-2, C-NORM-9).
- `isHoliday("2026-04-03")` without `uf`: `true`. Good Friday, `consensus` (R4, pending decision 1).
- `isHoliday("2026-04-05")` without `uf`: `false`. Easter Sunday is not a holiday (R4 marks only the Friday).
- `isHoliday("2026-02-17")` without `uf`: `false`. Carnival is a federal optional point (R5).
- `isHoliday("2026-02-17", { uf: "RJ" })`: `true`. Carnival Tuesday is an RJ state law (R6, R12).
- `isHoliday("2026-06-04")` without `uf`: `false` (R5). With `"RJ"`: `true` (R12). With `"MT"`: `false` (no MT row).
- `isHoliday("2026-10-28")` without `uf`: `false`. Federal Public Servants Day, 2026 optional point (R5; Portaria MGI 11.460/2025 art. 1 XIII). Note: `dr-partc` C2 cites a later move to 30/10 by Portaria MGI 8.821/2026 (not saved in `spec/evidence`).
- `isHoliday("2023-11-20")` without `uf`: `false`. `isHoliday("2024-11-20")` without `uf`: `true`. Lei 14.759/2023 applies from 2023-12-22 (R3, R14).
- `isHoliday("2026-07-25", { uf: "AP" })`: `false`. São Tiago is not a holiday (AP, `not_holiday`; ADI 4820 `read` strikes down Lei 1.696/2012; Lei 2.430/2019 is not in the ADI text).
- `isHoliday("2026-06-18", { uf: "RO" })`: `false`. Dia do Evangélico is not a holiday in RO (ADI 3940 `read` strikes down Lei 1.026/2001, but the STF page does not name 18/06 or Dia do Evangélico).
- `isHoliday("2026-12-19", { uf: "PR" })`: `false`. Lei 18.384/2014.
- `isHoliday("2026-11-25", { uf: "SC" })`: `false`. 25/11/2026 is a Wednesday and moves to the following Sunday (R13).
- `isHoliday("2026-11-29", { uf: "SC" })`: `true`, pending decision 3: the SC holiday is the following Sunday (R13).
- `isHoliday("2028-11-25", { uf: "SC" })`: `true`. 25/11/2028 is a Saturday and does not move (R13).
- `isHoliday("2026-12-08", { uf: "AM" })`: `unsupported` (R7, R9, R10). AM is held by the 08/12 conflict row. Municipal is out.
- `isHoliday("2026-07-02", { uf: "BA" })`: `true`, `consensus` (R9, DEC-57). Status `unconfirmed`.
- `isHoliday("2026-06-23", { uf: "BA" })`: `false`. State optional point (BA).
- `isHoliday("2026-03-19", { uf: "CE" })`: `unsupported`. CE is held by the 25/03 conflict row (R7, R9).
- `isHoliday("2026-03-06", { uf: "PE" })`: `unsupported`. PE is held by the 06/03 conflict row (R9).
- `isHoliday("2026-07-08", { uf: "SE" })`: `unsupported` (R7, UF on hold).
- `isHoliday("2026-12-25", { uf: "ES" })`: `unsupported`. The hold covers the whole UF, national holidays included (R7).
- `isHoliday("2026-02-30", { uf: "ES" })`: `unsupported`. The UF is checked before the date (R7).
- `isHoliday("2026-12-25", { uf: "XX" })`: `invalid_argument` (C-NORM-9). `isHoliday("2026-12-25", { state: "SP" })`: `invalid_argument` (C-OPT-1).
- `getHolidays(2026, { uf: "ES" })`: `unsupported` (R7). `getHolidays(0)` and `getHolidays(10000)`: `invalid_argument` (R16).

## Examples

The full cases, with source and rules for each, are in `contract.json` (field `cases`). This table shows the main ones.

| Input | Function | Result | Rules | Case source kind | Source |
|---|---|---|---|---|---|
| `2026-01-01` (no UF) | isHoliday | true | R3 | official | `lei-662-1949` art. 1 |
| `2026-04-03` (no UF) | isHoliday | true | R4 | secondary | `dr-partc` C2 (Good Friday, 03/04/2026) |
| `2025-04-18` (no UF) | isHoliday | true | R4, R11 | derived | Easter 2025 (20/04) minus 2 days |
| `2026-04-05` (Easter 2026, no UF) | isHoliday | false | R11 | derived | Algorithm R11; matches `dr-partc` C2 |
| `2026-02-17` (no UF) | isHoliday | false | R5 | secondary | `dr-partc` C2 (optional point) |
| `2026-02-17` (RJ) | isHoliday | true | R6, R12 | secondary | `dr-partc` C3 (RJ, Lei 5.243/2008) |
| `2026-06-04` (RJ) | isHoliday | true | R12 | secondary | `dr-partc` C3 (RJ, Lei 11.002/2025; ADI 7898 `read`, Easter+60 vs +67 ambiguity open) |
| `2023-11-20` (no UF) | isHoliday | false | R3, R14 | official | `lei-14759-2023` art. 2 |
| `2024-11-20` (no UF) | isHoliday | true | R3, R14 | official | `lei-14759-2023` art. 2 |
| `2026-07-25` (AP) | isHoliday | false | R6 | cited | ADI 4820 (`read`: Lei 1.696/2012 unconstitutional); Lei 2.430/2019 (not in ADI) |
| `2026-12-19` (PR) | isHoliday | false | R6 | cited | Lei 18.384/2014 |
| `2026-11-25` (SC) | isHoliday | false | R13 | derived | Wednesday; moves to 29/11 (Sunday) |
| `2026-11-29` (SC) | isHoliday | true | R13 | derived | Sunday after 25/11 (pending decision 3) |
| `2026-12-22` | isBusinessDay | true | R17 | derived | Tuesday, not a holiday |
| `2026-12-26` | isBusinessDay | false | R17 | derived | Saturday |
| `2026-12-25` | isBusinessDay | false | R3, R17 | derived | Friday, national holiday |
| `addBusinessDays("2026-12-24", 1)` | addBusinessDays | `2026-12-28` | R18, R3, R17 | derived | 25/12 is a holiday; 26/12 and 27/12 are a weekend |
| `subBusinessDays("2026-12-28", 1)` | subBusinessDays | `2026-12-24` | R19, R3, R17 | derived | Mirror of the row above |
| `differenceInBusinessDays("2026-12-24", "2026-12-28")` | differenceInBusinessDays | 1 | R20, R17 | derived | Only 28/12 is a business day in (24/12, 28/12] |
| `addBusinessDays("2026-12-24", -1)` | addBusinessDays | error `invalid_argument` | R18 | convention | C-SIG-6 |
| `2026-12-25` (SP) | isHoliday | true | R3, R6 | official | `lei-662-1949` art. 1 |
| `2026-12-25` (ES) | isHoliday | unsupported | R7 | convention | DEC-57, DEC-70: the hold covers the whole UF |
| `2026-02-30` | isHoliday | false | R2 | convention | C-SIG-1 |
| `2026-12-25` (XX) | isHoliday | invalid_argument | C-NORM-9 | convention | Unknown UF |
| `getHolidays(2026)` | getHolidays | 10 items, `scope` `BR` | R3, R4, R15 | secondary | `dr-partc` C2 (federal calendar 2026) |
| `getHolidays(2026, { uf: "SP" })` | getHolidays | 11 items (includes 09/07 `SP`) | R6, R15 | secondary | `dr-partc` C2 and C3 (SP) |
| `getHolidays(2024)` | getHolidays | 10 items (includes 20/11) | R3, R11, R14 | derived | Rules R3, R11 and the 20/11 start |
| `getHolidays(2023)` | getHolidays | 9 items (no 20/11) | R3, R14 | official | `lei-14759-2023` art. 2 |
| `getHolidays(2026, { uf: "ES" })` | getHolidays | unsupported | R7 | convention | DEC-57 |
| `getHolidays(0)` | getHolidays | invalid_argument | R16 | convention | C-SIG-10 |
| `getHolidays(0, { uf: "ES" })` | getHolidays | unsupported | R7, R16 | convention | C-SIG-12 |
| `"2024-01-01"` | convertToWords | `"primeiro de janeiro de dois mil e vinte e quatro"` | R22 | convention | DEC-154 |
| `"2024-03-02"` | convertToWords | `"dois de março de dois mil e vinte e quatro"` | R22 | convention | DEC-154 |
| `"2024-04-31"` | convertToWords | error `invalid_input` | R21 | convention | C-SIG-10 |

Case source kinds: `official` is a Tier 1 law text read in `spec/evidence`. `secondary` is the `dr-partc` compilation (Tier 2), or a law it cites. `derived` was computed from the rules (R11, R12, R13). `convention` is a choice of this spec (C-PROV-3). No case relies on a partial text as its only source.

## Open points

Each decision gives the recommendation, which is what this document already applies. It stays `pending decision (DEC-88)` until a person decides. Changing an option changes the rows and cases named, in the same change.

1. **Good Friday (R4). Pending decision (DEC-88).** Options: (a) a national holiday, by federal practice (Portaria MGI 11.460/2025, `dr-partc` C2) and CPC business-day counting (`dr-partc` C1); (b) a municipal religious holiday, as Lei 9.093/1995 art. 2 says, outside the national scope. **Recommendation: (a)**, with `consensus` and `cited`, because the 2026 federal calendar lists it. The only law text read points to (b), and that is recorded.
2. **The UF scope includes the national one (R6). Pending decision (DEC-88).** Options: (a) yes: `isHoliday` with `uf` includes 25/12; (b) no: only the UF's row. No source says so. **Recommendation: (a)**, because every national holiday is a holiday in every UF, and the list per UF (`getHolidays`) is then complete.
3. **Showing SC 25/11 (R13). Pending decision (DEC-88).** Options: (a) the holiday is the following Sunday (`isHoliday` on that Sunday gives `true`, 25/11 gives `false`, and `getHolidays` lists the Sunday); (b) 25/11 stays the holiday, and no Sunday appears. The difference also shows on business days: with (a), 25/11 from Monday to Friday is a business day; with (b), it is not. **Recommendation: (a)**. The compilation says the date "transfers automatically to the following Sunday", which is (a).
4. **Year range (R16). Pending decision (DEC-88).** No source gives a range. Options: (a) 1 to 9999, with each row applying from its `validFrom`; (b) limit to 2026, the only calendar read. **Recommendation: (a)**. Rows without `validFrom` apply in every year, which is wrong before 1949 for the federal holidays: setting their start (Lei 662/1949 art. 4 and Lei 6.802/1980 art. 2, with the DOU publication dates) is the next step.
5. **The `name` column and the `Holiday` record (R15). Pending decision (DEC-88).** Options: (a) a `name` column in the table, with the Portuguese name; (b) a separate name table, keyed by `uf` and `rule`. **Recommendation: (a)**: one row has one rule and one name, and the table stays in one place. This adds an eighth column to the table of DEC-73.
6. **Text of the state laws (DEC-75). Pending decision (DEC-88).** No state law text is in `spec/evidence`, and `sources.json` does not cover the state portals. Options: (a) keep the `read` status of the earlier notes, with no proof in the repository; (b) download and vendor the texts (new ids in `sources.json`), and only then mark `read`. **Recommendation: (b)**, and `cited` until then. The brief's rule is `read` only with text in `spec/evidence`. Also open: ids for the state laws in the table.
7. **Rows left out, and the state 20/11 laws. Pending decision (DEC-88).** Left out: AC 20/01, DF Corpus Christi, MA 08/03, AP 15/05 (listed above). And the state 20/11 laws of AM, AP, RJ and SP, which coincide with the national holiday from 2024. **Recommendation:** leave these out until the text is read. The effect: before 2024, `isHoliday("2023-11-20", { uf: "RJ" })` gives `false`, although Lei 4.007/2002 (RJ, `dr-partc` C3) may give `true`. That gap is recorded.
8. **Lei 11.002/2025 (RJ, Corpus Christi). Pending decision (DEC-88).** ADI 7898 (`read`) quotes art. 2 ("in force on publication"), but does not give the publication date, so `validFrom` remains empty. The ementa says "11.002/2015" by typo; the body says 22/10/2025. Art. 1 says "primeira quinta-feira após decorridos sessenta dias do Domingo de Páscoa": in 2026, Easter + 60 is a Thursday (4 June), so "the first Thursday after 60 days have elapsed" could mean 4 June or 11 June (Easter + 67). Needs a human decision. Until then, Easter + 60 is kept.
9. **Easter algorithm (R11). Open point, no decision.** No source read defines Easter. The algorithm is our choice. It matches 03/04/2026 and 04/06/2026 (`dr-partc` C2) and the Easter Sundays of 2024 to 2027 (known dates, no source read). A citable source or test vectors from an official document are still missing.
10. **`date.convertToWords` (DEC-146, DEC-154).** Written as a convention helper (DEC-150), built on `number.convertToWords` (R21, R22). It takes an ISO date (C-SIG-10, DEC-71). The form is our own convention, and no outside source settles it, so it claims no provenance beyond convention. Its contract cases come with the implementation. If a source is found that prints the form, the helper can be re-labelled.
11. **Provenance of `isHoliday` and `getHolidays`.** `consensus`, with status `cited`: the weakest of the normative rules (C-PROV-1, DEC-49). The RJ and Good Friday rows are the reason. When the `consensus` rows are read, the function can move up.
12. **States on hold (DEC-57, DEC-48).** ES, MS, RN, RS, RR, SE and TO have held rows (leads). AM, CE and PE are held by their conflict rows. None enters the engine while the hold lasts. Resolving a conflict releases its UF.
