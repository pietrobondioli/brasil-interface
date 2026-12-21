import { BrasilInterfaceApiError } from "../errors.js";
import { type Client, type ClientOptions, clientOf, get, jsonOf, mismatch } from "../http.js";
import { DAY, isoDate, parseDay, tenYearsLater } from "../isoDate.js";

export type GetSeriesOptions = ClientOptions;

export interface SeriesPoint {
  readonly date: string;
  readonly value: string;
}

const BASE_URL = "https://api.bcb.gov.br";
const REPLY_DATE = /^(?<day>[0-9]{2})\/(?<month>[0-9]{2})\/(?<year>[0-9]{4})$/u;
const DECIMAL = /^-?[0-9]+(?:\.[0-9]+)?$/u;

/** The day of a date argument, or `invalid_input` (R2). */
function dateOf(fn: string, value: unknown): number {
  const day = parseDay(value);
  if (day === undefined) {
    throw new BrasilInterfaceApiError("invalid_input", fn, `${fn}: not an ISO date: ${value}`);
  }
  return day;
}

/** Consecutive windows of at most ten years, in date order (R3). */
function windows(start: number, end: number): [number, number][] {
  const last = tenYearsLater(start) - DAY;
  return last < end ? [[start, last], ...windows(last + DAY, end)] : [[start, end]];
}

/** The `dd/MM/yyyy` form the API reads (R4). */
function brazilian(day: number): string {
  return isoDate(day).split("-").reverse().join("/");
}

/** One object of a reply (R5). */
function pointOf(fn: string, item: unknown): SeriesPoint {
  const { data, valor } = new Object(item) as Record<string, unknown>;
  const { day, month, year } = REPLY_DATE.exec(String(data))?.groups ?? {};
  const date = `${year}-${month}-${day}`;
  if (parseDay(date) === undefined || typeof valor !== "string" || !DECIMAL.test(valor)) {
    throw mismatch(fn);
  }
  return { date, value: valor };
}

/** The points of one window. A 404 with an `erro` object means there are none (R6, R7). */
async function windowPoints(client: Client, path: string): Promise<SeriesPoint[]> {
  const { fn } = client;
  const reply = await get(client, path);
  const body = jsonOf(reply.text);
  if (reply.status === 404) {
    const { erro } = new Object(body) as Record<string, unknown>;
    if (typeof erro === "object" && erro !== null) {
      return [];
    }
    throw new BrasilInterfaceApiError("not_found", fn, `${fn}: HTTP 404`);
  }
  if (!Array.isArray(body)) {
    throw mismatch(fn);
  }
  return body.map((item) => pointOf(fn, item));
}

/** The points of a series from `startDate` to `endDate`, both included, in date order. */
export async function getSeries(
  code: number,
  startDate: string,
  endDate: string,
  options?: GetSeriesOptions,
): Promise<readonly SeriesPoint[]> {
  const fn = "bcbSgs.getSeries";
  const client = clientOf(fn, BASE_URL, options);
  if (!Number.isSafeInteger(code) || code < 1) {
    throw new BrasilInterfaceApiError("invalid_argument", fn, `${fn}: code must be 1 or more`);
  }
  const start = dateOf(fn, startDate);
  const end = dateOf(fn, endDate);
  if (start > end) {
    throw new BrasilInterfaceApiError("invalid_argument", fn, `${fn}: startDate is after endDate`);
  }
  const points: SeriesPoint[] = [];
  for (const [from, to] of windows(start, end)) {
    const range = `dataInicial=${brazilian(from)}&dataFinal=${brazilian(to)}`;
    const path = `/dados/serie/bcdata.sgs.${code}/dados?formato=json&${range}`;
    points.push(...(await windowPoints(client, path)));
  }
  return points.sort((a, b) => a.date.localeCompare(b.date));
}
