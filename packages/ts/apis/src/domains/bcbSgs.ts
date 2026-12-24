import { BrasilInterfaceApiError, badArgument } from "../errors.js";
import { type Client, type ClientOptions, clientOf, get, jsonOf } from "../http.js";
import { mismatch } from "../reply.js";
import { DAY, isoDate, parseDay, tenYearsLater } from "../isoDate.js";

/** One value of an SGS series. `value` is a decimal string, kept exact. */
export interface SeriesPoint {
  /** ISO date, `YYYY-MM-DD`. */
  readonly date: string;
  /** The value as SGS publishes it, e.g. `"13.75"`. */
  readonly value: string;
}

const BASE_URL = "https://api.bcb.gov.br";
const REPLY_DATE = /^(?<day>[0-9]{2})\/(?<month>[0-9]{2})\/(?<year>[0-9]{4})$/u;
const DECIMAL = /^-?[0-9]+(?:\.[0-9]+)?$/u;

/** The day of a date argument, or `invalid_input` (R2). */
function dateOf(fn: string, field: string, value: unknown): number {
  const day = parseDay(value);
  if (day === undefined) {
    throw new BrasilInterfaceApiError("invalid_input", fn, `${fn}: ${field} is not an ISO date`, {
      rule: "bcbSgs.R2",
      field,
    });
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
  const groups = typeof data === "string" ? REPLY_DATE.exec(data)?.groups : undefined;
  const { day, month, year } = groups ?? {};
  const date = `${year}-${month}-${day}`;
  if (parseDay(date) === undefined || typeof valor !== "string" || !DECIMAL.test(valor)) {
    throw mismatch(fn);
  }
  return { date, value: valor };
}

/** The points of one window. A 404 with an `erro` object means there are none; a list there is not one (R6, R7). */
async function windowPoints(client: Client, path: string): Promise<SeriesPoint[]> {
  const { fn } = client;
  const reply = await get(client, path);
  const body = jsonOf(reply.text);
  if (reply.status === 404) {
    const { erro } = new Object(body) as Record<string, unknown>;
    if (typeof erro === "object" && erro !== null && !Array.isArray(erro)) {
      return [];
    }
    throw new BrasilInterfaceApiError("not_found", fn, `${fn}: HTTP 404`, { rule: "bcbSgs.R7" });
  }
  if (!Array.isArray(body)) {
    throw mismatch(fn);
  }
  return body.map((item) => pointOf(fn, item));
}

/** The points of one series between two dates, in date order (R2 to R11). `fn` is the spec id of the caller. */
async function series(
  fn: string,
  code: number,
  [startDate, endDate]: readonly [string, string],
  options: ClientOptions | undefined,
): Promise<readonly SeriesPoint[]> {
  const client = clientOf(fn, BASE_URL, options);
  const start = dateOf(fn, "startDate", startDate);
  const end = dateOf(fn, "endDate", endDate);
  if (start > end) {
    throw badArgument(fn, "startDate", "bcbSgs.R2", "startDate is after endDate");
  }
  const points: SeriesPoint[] = [];
  for (const [from, to] of windows(start, end)) {
    const range = `dataInicial=${brazilian(from)}&dataFinal=${brazilian(to)}`;
    const path = `/dados/serie/bcdata.sgs.${code}/dados?formato=json&${range}`;
    points.push(...(await windowPoints(client, path)));
  }
  return points.sort((a, b) => a.date.localeCompare(b.date));
}

/**
 * Values of an SGS series (Banco Central do Brasil) between two ISO dates, both included, in date order.
 * A range longer than ten years is split into several requests. Throws {@link BrasilInterfaceApiError}:
 * `invalid_argument` for a bad code or option, `invalid_input` for a bad date, and a network or upstream kind when the call fails.
 */
export async function getSeries(
  code: number,
  startDate: string,
  endDate: string,
  options?: ClientOptions,
): Promise<readonly SeriesPoint[]> {
  const fn = "bcbSgs.getSeries";
  clientOf(fn, BASE_URL, options);
  if (!Number.isSafeInteger(code) || code < 1) {
    throw badArgument(fn, "code", "bcbSgs.R1", "code must be 1 or more");
  }
  return await series(fn, code, [startDate, endDate], options);
}

/**
 * The daily Selic rate (SGS series 11, in % a.d.) between two ISO dates, in date order (bcbSgs.R11).
 * Same checks and errors as {@link getSeries}.
 */
export async function selic(
  startDate: string,
  endDate: string,
  options?: ClientOptions,
): Promise<readonly SeriesPoint[]> {
  return await series("bcbSgs.selic", 11, [startDate, endDate], options);
}

/**
 * The monthly IPCA change (SGS series 433, "Var. % mensal") between two ISO dates, in date order (bcbSgs.R12).
 * Same checks and errors as {@link getSeries}.
 */
export async function ipca(
  startDate: string,
  endDate: string,
  options?: ClientOptions,
): Promise<readonly SeriesPoint[]> {
  return await series("bcbSgs.ipca", 433, [startDate, endDate], options);
}

/**
 * The daily CDI rate (SGS series 12, in % a.d.) between two ISO dates, in date order (bcbSgs.R13).
 * Same checks and errors as {@link getSeries}.
 */
export async function cdi(
  startDate: string,
  endDate: string,
  options?: ClientOptions,
): Promise<readonly SeriesPoint[]> {
  return await series("bcbSgs.cdi", 12, [startDate, endDate], options);
}
