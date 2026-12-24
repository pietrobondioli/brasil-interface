/** Calendar days as whole numbers: days since 1970-01-01, Gregorian, with no time or time zone. */

const DAY_MS = 86_400_000;
const ISO = /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/u;

/** The day of an ISO date known to exist. */
export function dayOf(iso: string): number {
  return Date.parse(`${iso}T00:00:00Z`) / DAY_MS;
}

/** The ISO date of a day in years 0001 to 9999. */
export function isoDate(day: number): string {
  return new Date(day * DAY_MS).toISOString().slice(0, 10);
}

const FIRST = dayOf("0001-01-01");
const LAST = dayOf("9999-12-31");

/** Whether a day has an ISO date (C-SIG-10). False for NaN. */
export function inRange(day: number): boolean {
  return day >= FIRST && day <= LAST;
}

/** The day of a value, or undefined when it is not the ISO date of a real day (C-SIG-10). */
export function parseDay(value: unknown): number | undefined {
  if (typeof value !== "string" || !ISO.test(value)) {
    return undefined;
  }
  const day = dayOf(value);
  // Date.parse can roll 30 February over to March, so the day must print back as it came.
  return inRange(day) && isoDate(day) === value ? day : undefined;
}

/** 0 for Sunday to 6 for Saturday. */
export function weekday(day: number): number {
  return new Date(day * DAY_MS).getUTCDay();
}
