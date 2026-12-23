import { BrasilInterfaceError, badArgument } from "../errors.js";
import { dateHolidays, type DateHolidaysRow } from "../generated/data.js";
import { dayOf, inRange, isoDate, parseDay, weekday } from "../isoDate.js";
import { isAbsent, rejectUndeclared } from "../options.js";
import { ufOf } from "../uf.js";
import { convertToWords as numberWords } from "./number.js";

/** Options for {@link isHoliday}. */
export interface IsHolidayOptions {
  /** A UF code, e.g. `"SP"`. Adds that UF's holidays to the national ones. Omit for national holidays only. */
  uf?: string;
}

/** Options of the business-day functions: the same as {@link IsHolidayOptions}. */
export type BusinessDayOptions = IsHolidayOptions;

export type IsBusinessDayOptions = BusinessDayOptions;
export type AddBusinessDaysOptions = BusinessDayOptions;
export type SubBusinessDaysOptions = BusinessDayOptions;
export type DifferenceInBusinessDaysOptions = BusinessDayOptions;

const FIRST_DAY = dayOf("0001-01-01");
const LAST_DAY = dayOf("9999-12-31");

/** Options for {@link getHolidays}. */
export interface GetHolidaysOptions {
  /** A UF code, e.g. `"SP"`. Adds that UF's holidays to the national ones. Omit for national holidays only. */
  uf?: string;
}

/** One holiday, as {@link getHolidays} returns it. */
export interface Holiday {
  readonly date: string;
  readonly name: string;
  readonly scope: string;
}

/** A row that says a day is a holiday. Only rows that say something else can lack a name. */
interface HolidayRow extends DateHolidaysRow {
  readonly name: string;
}

/** Easter Sunday of a year, as a day (date.R11: Meeus, Jones and Butcher). */
function easter(year: number): number {
  const a = year % 19;
  const b = Math.floor(year / 100);
  const c = year % 100;
  const g = Math.floor((b - Math.floor((b + 8) / 25) + 1) / 3);
  const h = (19 * a + b - Math.floor(b / 4) - g + 15) % 30;
  const l = (32 + 2 * (b % 4) + 2 * Math.floor(c / 4) - h - (c % 4)) % 7;
  const m = Math.floor((a + 11 * h + 22 * l) / 451);
  const n = h + l - 7 * m + 114;
  return dayIn(year, Math.floor(n / 31), (n % 31) + 1);
}

function dayIn(year: number, month: number, day: number): number {
  const [y, m, d] = [String(year).padStart(4, "0"), month, day].map((n) =>
    String(n).padStart(2, "0"),
  );
  return dayOf(`${y}-${m}-${d}`);
}

/** The day a row's rule gives in a year: `MM-DD`, `easter+n`, `easter-n` or `date.R13`. */
function dayOfRule(rule: string, year: number): number {
  if (rule.startsWith("easter")) {
    return easter(year) + Number(rule.slice("easter".length));
  }
  if (rule === "date.R13") {
    // SC, 25 November: a weekday moves to the next Sunday.
    const day = dayIn(year, 11, 25);
    const w = weekday(day);
    return w === 0 || w === 6 ? day : day + 7 - w;
  }
  return dayIn(year, Number(rule.slice(0, 2)), Number(rule.slice(3)));
}

/** The date a row gives in a year, or undefined when its law is not in force on that date (R5). */
function dateOf(row: HolidayRow, year: number): string | undefined {
  const date = isoDate(dayOfRule(row.rule, year));
  const from = row.validFrom ?? date;
  const until = row.validUntil ?? date;
  return from <= date && date <= until ? date : undefined;
}

/** National rows, plus the UF's. A UF with a row on hold is `unsupported` for every date (R7). */
function rowsFor(fn: string, options: { uf?: string } | undefined): HolidayRow[] {
  rejectUndeclared(fn, ["uf"], options);
  const uf = options?.uf;
  const scope = isAbsent(uf) ? "BR" : ufOf(fn, uf);
  const rows = dateHolidays.filter((row) => row.uf === "BR" || row.uf === scope);
  if (rows.some((row) => row.answer === "unsupported")) {
    throw new BrasilInterfaceError(
      "unsupported",
      fn,
      `${fn}: the holidays of ${scope} are on hold`,
      { rule: "date.R7" },
    );
  }
  return rows.filter((row): row is HolidayRow => row.answer === "holiday");
}

/** Date, then scope, then name (R15). No two holidays share all three. */
function orderKey({ date, scope, name }: Holiday): string {
  return `${date} ${scope} ${name}`;
}

/**
 * Tells whether the day (`YYYY-MM-DD`) is a national holiday. With `uf`, also a holiday of that UF (date.R6).
 * Throws {@link BrasilInterfaceError} (`invalid_argument`) for an unknown UF, and (`unsupported`) for a UF whose rules are on hold.
 */
export function isHoliday(date: string, options?: IsHolidayOptions): boolean {
  const rows = rowsFor("date.isHoliday", options);
  const day = parseDay(date);
  return (
    day !== undefined && rows.some((row) => dateOf(row, Number(date.slice(0, 4))) === isoDate(day))
  );
}

/**
 * Lists the holidays of a year: the national ones and, with `uf`, that UF's.
 * Throws {@link BrasilInterfaceError} (`invalid_argument`) for an unknown UF, and (`unsupported`) for a UF whose rules are on hold.
 */
export function getHolidays(year: number, options?: GetHolidaysOptions): readonly Holiday[] {
  const fn = "date.getHolidays";
  const rows = rowsFor(fn, options);
  if (!Number.isInteger(year) || year < 1 || year > 9999) {
    throw badArgument(fn, "year", "date.R16", "year must be 1 to 9999");
  }
  return rows
    .flatMap((row) => {
      const date = dateOf(row, year);
      return date === undefined ? [] : [{ date, name: row.name, scope: row.uf }];
    })
    .sort((a, b) => (orderKey(a) < orderKey(b) ? -1 : 1));
}

/**
 * The business days of one scope (date.R17). Each year's holidays are read once per call, not once per day (DEC-261).
 */
class Calendar {
  private readonly rows: readonly HolidayRow[];
  private readonly years = new Map<number, Set<number>>();

  constructor(rows: readonly HolidayRow[]) {
    this.rows = rows;
  }

  /** Monday to Friday, and not a holiday of the scope. */
  business(day: number): boolean {
    const w = weekday(day);
    if (w === 0 || w === 6) {
      return false;
    }
    const year = Number(isoDate(day).slice(0, 4));
    let holidays = this.years.get(year);
    if (holidays === undefined) {
      holidays = new Set();
      for (const row of this.rows) {
        const date = dateOf(row, year);
        if (date !== undefined) {
          holidays.add(dayOf(date));
        }
      }
      this.years.set(year, holidays);
    }
    return !holidays.has(day);
  }
}

/**
 * Tells whether the day (`YYYY-MM-DD`) is a business day for the scope: Monday to Friday and not a holiday (date.R17).
 * A value that is not a date gives `false` (C-SIG-1, DEC-260). Throws for a bad option, as {@link isHoliday}.
 */
export function isBusinessDay(date: string, options?: IsBusinessDayOptions): boolean {
  const calendar = new Calendar(rowsFor("date.isBusinessDay", options));
  const day = parseDay(date);
  return day !== undefined && calendar.business(day);
}

/**
 * Walks `n` business days from a date, forward (`step` 1) or back (`step` -1). Options, then `n`, then the date are checked (C-SIG-12).
 */
function walk(
  { fn, rule, step }: { fn: string; rule: string; step: 1 | -1 },
  date: string,
  n: number,
  options: BusinessDayOptions | undefined,
): string {
  const calendar = new Calendar(rowsFor(fn, options));
  if (!Number.isInteger(n) || n < 0) {
    throw badArgument(fn, "n", rule, "n must be a whole number, 0 or more");
  }
  const day = parseDay(date);
  if (day === undefined) {
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: the date is not a real day`, {
      rule: "date.R2",
    });
  }
  // Each business day is at least one day away: more than the days left is past the range (DEC-261).
  const room = step > 0 ? LAST_DAY - day : day - FIRST_DAY;
  if (n > room) {
    throw outOfRange(fn, rule);
  }
  let cur = day;
  let left = n;
  while (left > 0) {
    cur += step;
    if (!inRange(cur)) {
      throw outOfRange(fn, rule);
    }
    if (calendar.business(cur)) {
      left -= 1;
    }
  }
  return isoDate(cur);
}

function outOfRange(fn: string, rule: string): BrasilInterfaceError {
  return new BrasilInterfaceError(
    "out_of_range",
    fn,
    `${fn}: the result is outside 0001-01-01 to 9999-12-31`,
    {
      rule,
    },
  );
}

/**
 * Returns the n-th business day after the date. `n` 0 returns the date unchanged (date.R18).
 * Throws {@link BrasilInterfaceError}: `invalid_argument` for a negative or non-integer `n`, `invalid_input` for a bad date,
 * `out_of_range` past 9999-12-31, and the option errors of {@link isHoliday}.
 */
export function addBusinessDays(date: string, n: number, options?: AddBusinessDaysOptions): string {
  return walk({ fn: "date.addBusinessDays", rule: "date.R18", step: 1 }, date, n, options);
}

/**
 * Returns the n-th business day before the date. `n` 0 returns the date unchanged (date.R19).
 * Throws as {@link addBusinessDays}, with `out_of_range` before 0001-01-01.
 */
export function subBusinessDays(date: string, n: number, options?: SubBusinessDaysOptions): string {
  return walk({ fn: "date.subBusinessDays", rule: "date.R19", step: -1 }, date, n, options);
}

/**
 * Counts the business days after `startDate` up to and including `endDate` (date.R20). When `endDate` is before
 * `startDate`, the count is negative. Throws {@link BrasilInterfaceError} for a bad date (`invalid_input`) or option.
 */
export function differenceInBusinessDays(
  startDate: string,
  endDate: string,
  options?: DifferenceInBusinessDaysOptions,
): number {
  const fn = "date.differenceInBusinessDays";
  const calendar = new Calendar(rowsFor(fn, options));
  const start = parseDay(startDate);
  const end = parseDay(endDate);
  if (start === undefined || end === undefined) {
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: a date is not a real day`, {
      rule: "date.R2",
    });
  }
  const [lo, hi] = start <= end ? [start, end] : [end, start];
  let count = 0;
  for (let day = lo + 1; day <= hi; day += 1) {
    if (calendar.business(day)) {
      count += 1;
    }
  }
  // A zero count stays +0: -0 would not match 0 in a deep comparison.
  return start <= end || count === 0 ? count : -count;
}

const MONTHS = [
  "janeiro",
  "fevereiro",
  "março",
  "abril",
  "maio",
  "junho",
  "julho",
  "agosto",
  "setembro",
  "outubro",
  "novembro",
  "dezembro",
];

/**
 * The date written out in words, in lower case: `2024-03-02` is `dois de março de dois mil e vinte e quatro`
 * (date.R22). Throws {@link BrasilInterfaceError} (`invalid_input`) for a value that is not an existing ISO date (date.R21).
 */
export function convertToWords(value: string): string {
  const fn = "date.convertToWords";
  if (parseDay(value) === undefined) {
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value is not an ISO date`, {
      rule: "date.R21",
    });
  }
  const day = Number(value.slice(8)) === 1 ? "primeiro" : numberWords(value.slice(8));
  const month = MONTHS[Number(value.slice(5, 7)) - 1] as string;
  return `${day} de ${month} de ${numberWords(value.slice(0, 4))}`;
}
