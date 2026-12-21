/** Calendar days as UTC milliseconds, Gregorian, with no time or time zone. */

export const DAY = 86_400_000;
const ISO = /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/u;
const FIRST = Date.parse("0001-01-01T00:00:00Z");

/** The ISO date of a day in years 0001 to 9999. */
export function isoDate(day: number): string {
  return new Date(day).toISOString().slice(0, 10);
}

/** The day of a value, or undefined when it is not the ISO date of a real day (C-SIG-10). */
export function parseDay(value: unknown): number | undefined {
  if (typeof value !== "string" || !ISO.test(value)) {
    return undefined;
  }
  const day = Date.parse(`${value}T00:00:00Z`);
  // Date.parse can roll 30 February over to March, so the day must print back as it came.
  return day >= FIRST && isoDate(day) === value ? day : undefined;
}

/** The same day ten years later; 29 February gives 1 March. */
export function tenYearsLater(day: number): number {
  const date = new Date(day);
  return date.setUTCFullYear(date.getUTCFullYear() + 10);
}
