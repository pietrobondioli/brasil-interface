import { BrasilInterfaceApiError, badArgument } from "./errors.js";
import { Item, NUMBER_KEY } from "./reply.js";

/** Options of every client (C-NET-2). */
export interface ClientOptions {
  /** Root of the API, to use a proxy or a test server. */
  baseUrl?: string;
  /** Milliseconds for each request, body included. Default 10 000. */
  timeout?: number;
  /** The `User-Agent` header. */
  userAgent?: string;
}

/** Where and how one call sends its requests. `fn` is the spec id its errors carry. */
export interface Client {
  readonly fn: string;
  readonly baseUrl: string;
  readonly timeout: number;
  readonly userAgent: string;
}

/** A 2xx or 404 reply. */
export interface Reply {
  readonly status: number;
  readonly text: string;
}

export const VERSION = "0.1.0";
const DECLARED = ["baseUrl", "timeout", "userAgent"];
const DEFAULT_TIMEOUT = 10_000;
/** A longer timer fires at once: Node keeps the delay in 32 bits. */
const LONGEST_TIMER = 2_147_483_647;
/** Waits before the first and the second retry (C-NET-3). */
const WAITS = [1000, 2000];
const RETRY_STATUS = [502, 503, 504];
/** The longest wait a `Retry-After` gives, in seconds (DEC-343). */
const MAX_WAIT = 2_147_483_647;
/** The most body bytes a 2xx reply may have (DEC-340). */
const MAX_BODY = 32 * 1024 * 1024;
/**
 * `URL` alone also takes `https:host`, `https:///host`, spaces and line breaks. The path goes at the end: no `?`, `#` or
 * backslash (DEC-348). The characters are written out, not as ranges, and there is no `i` flag: it folds U+017F and
 * U+212A into ASCII (DEC-349).
 */
const WEB_ROOT =
  /^[hH][tT][tT][pP][sS]?:\/\/(?![/?#])[!"$%&'()*+,\-./0-9:;<=>@A-Z\[\]^_`a-z{|}~]+$/u;
/** A path segment that names its parent or itself, with or without percent-encoding (DEC-348). */
const DOT_SEGMENT = /^(?:\.|%2e){1,2}$/iu;
/** A port is 1 to 5 digits with no leading zero (DEC-350). */
const PORT = /^[1-9][0-9]{0,4}$/u;
/** The text after the last `:` of an authority: a port, or the end of a bracketed IPv6 host. */
const AFTER_COLON = /:(?<port>[^:\]]*)$/u;
/** Printable ASCII and not only spaces: a line break would start another header. */
const USER_AGENT = /^ *[!-~][ -~]*$/u;
const FINAL_SLASH = /\/$/u;
const SECONDS = /^[0-9]+$/u;
const SPACES_AROUND = /^[ \t]+|(?<![ \t])[ \t]+$/gu; // the lookbehind keeps a long run inside linear
/** The three formats of RFC 9110, section 5.6.7: `Sun, 06 Nov 1994`, `Sunday, 06-Nov-94` and `Sun Nov  6 ... 1994`. */
const DAY = "(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)";
const LONG_DAY = "(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)";
const MONTH = "(?<month>Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)";
const CLOCK = "(?<time>(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9])";
const HTTP_DATES = [
  new RegExp(`^${DAY}, (?<day>[0-9]{2}) ${MONTH} (?<year>[0-9]{4}) ${CLOCK} GMT$`, "u"),
  new RegExp(`^${LONG_DAY}, (?<day>[0-9]{2})-${MONTH}-(?<year>[0-9]{2}) ${CLOCK} GMT$`, "u"),
  new RegExp(`^${DAY} ${MONTH} (?<day>[ 0-9][0-9]) ${CLOCK} (?<year>[0-9]{4})$`, "u"),
];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** The client for a call, or `invalid_argument` for an option it does not have or a bad value (C-OPT-1). */
export function clientOf(fn: string, defaultUrl: string, options?: ClientOptions | null): Client {
  const given: unknown = options ?? {}; // null is no options (DEC-334)
  if (Object.prototype.toString.call(given) !== "[object Object]") {
    throw badArgument(fn, "options", "C-OPT-1", "options must be an object");
  }
  const own = given as ClientOptions;
  const bad = Object.keys(own).find((key) => !DECLARED.includes(key));
  if (bad !== undefined) {
    throw badArgument(fn, bad, "C-OPT-1", `unknown option ${bad}`);
  }
  // A null value is not given (DEC-334). A wrong type is C-OPT-2; a bad value is C-NET-2.
  const baseUrl = own.baseUrl ?? defaultUrl;
  const timeout = own.timeout ?? DEFAULT_TIMEOUT;
  const userAgent = own.userAgent ?? `brasil-interface/${VERSION}`;
  if (typeof baseUrl !== "string") {
    throw badArgument(fn, "baseUrl", "C-OPT-2", "baseUrl must be a string");
  }
  if (typeof userAgent !== "string") {
    throw badArgument(fn, "userAgent", "C-OPT-2", "userAgent must be a string");
  }
  if (typeof timeout !== "number") {
    throw badArgument(fn, "timeout", "C-OPT-2", "timeout must be a number of milliseconds");
  }
  if (!Number.isInteger(timeout) || timeout <= 0) {
    throw badArgument(
      fn,
      "timeout",
      "C-NET-2",
      "timeout must be a whole number of milliseconds above 0",
    );
  }
  if (
    !(WEB_ROOT.test(baseUrl) && URL.canParse(baseUrl) && namesOneHost(baseUrl)) ||
    new URL(baseUrl).port === "0"
  ) {
    throw badArgument(fn, "baseUrl", "C-NET-2", "baseUrl must be an absolute http or https URL");
  }
  if (!USER_AGENT.test(userAgent)) {
    throw badArgument(fn, "userAgent", "C-NET-2", "userAgent must be printable ASCII");
  }
  return { fn, baseUrl: baseUrl.replace(FINAL_SLASH, ""), timeout, userAgent };
}

/**
 * False for user info, a `%` in the host, a port that is empty, has a leading zero or is not a number, and a dot
 * segment in the path. Each is refused before any request, and the message never shows the user info (DEC-348, DEC-350).
 */
function namesOneHost(baseUrl: string): boolean {
  const rest = baseUrl.slice(baseUrl.indexOf("//") + 2);
  const [authority = "", ...path] = rest.split("/");
  if (authority.includes("@") || authority.includes("%")) {
    return false;
  }
  const port = AFTER_COLON.exec(authority)?.groups?.["port"];
  if (port !== undefined && (!PORT.test(port) || Number(port) > 65_535)) {
    return false;
  }
  return !path.some((segment) => DOT_SEGMENT.test(segment));
}

/** A two-digit year is in this century, or in the last one when that would be over 50 years ahead (C-NET-3). */
function fullYear(year: string): number {
  const now = new Date().getUTCFullYear();
  const near = now - (now % 100) + Number(year);
  return near > now + 50 ? near - 100 : near;
}

/** The instant of an HTTP date that names a real day, or NaN for any other text (C-NET-3, DEC-344). */
function httpDate(text: string): number {
  const found = HTTP_DATES.map((form) => form.exec(text)?.groups).find((g) => g !== undefined);
  if (found === undefined) {
    return Number.NaN;
  }
  // The regexes above name every group, so these are all set.
  const { day, month, year, time } = found as Record<"day" | "month" | "year" | "time", string>;
  const [hour, minute, second] = time.split(":").map(Number) as [number, number, number];
  const full = year.length === 2 ? fullYear(year) : Number(year);
  const monthIndex = MONTHS.indexOf(month);
  // setUTCFullYear keeps years 0 to 99 as they are; Date.UTC would read them as 1900 to 1999.
  const when = new Date(0);
  when.setUTCFullYear(full, monthIndex, Number(day));
  when.setUTCHours(hour, minute, second, 0);
  // A day the month does not have rolls over, so the date must read back as it was written.
  const real =
    when.getUTCFullYear() === full &&
    when.getUTCMonth() === monthIndex &&
    when.getUTCDate() === Number(day);
  // Year 0000 is no date a reply can name (C-NET-3).
  return real && full >= 1 ? when.getTime() : Number.NaN;
}

/** Seconds a `Retry-After` header asks for: null for neither form, or a wait over MAX_WAIT (C-NET-3, DEC-343). */
export function retryAfterOf(header: string): number | null {
  const text = header.replace(SPACES_AROUND, "");
  if (SECONDS.test(text)) {
    const seconds = Number(text);
    return seconds <= MAX_WAIT ? seconds : null;
  }
  const when = httpDate(text);
  if (Number.isNaN(when)) {
    return null;
  }
  // The wait is rounded up to a whole second (C-NET-3): a date 29.3 s away gives 30.
  const seconds = Math.max(0, Math.ceil((when - Date.now()) / 1000));
  return seconds <= MAX_WAIT ? seconds : null;
}

/** One request, with no retry. A 429 raises here; any other status comes back. */
async function request(client: Client, path: string): Promise<Reply> {
  const { fn, baseUrl, timeout, userAgent } = client;
  const signal = AbortSignal.timeout(Math.min(timeout, LONGEST_TIMER));
  try {
    const response = await fetch(baseUrl + path, {
      headers: { accept: "application/json", "user-agent": userAgent },
      redirect: "manual",
      signal,
    });
    if (response.status === 429) {
      // The body of a 429 is not read (DEC-340), so it is cancelled here, as for the other statuses below.
      await response.body?.cancel();
      const retryAfter = retryAfterOf(response.headers.get("retry-after") ?? "");
      throw new BrasilInterfaceApiError("rate_limited", fn, `${fn}: HTTP 429`, {
        rule: "C-ERR-2",
        retryAfter,
      });
    }
    const { status } = response;
    if (status !== 404 && !(status >= 200 && status < 300)) {
      // Only a 2xx or 404 body is read (DEC-340): a 404 can carry the reason (bcbSgs R6, R7). Another status is decided by its status alone.
      await response.body?.cancel();
      return { status, text: "" };
    }
    return { status, text: await bodyOf(fn, response) };
  } catch (error) {
    if (error instanceof BrasilInterfaceApiError) {
      throw error;
    }
    const kind = signal.aborted ? "timeout" : "network";
    throw new BrasilInterfaceApiError(kind, fn, `${fn}: ${kind}`, {
      rule: "C-ERR-2",
      cause: error,
    });
  }
}

/** The text of a 2xx reply: at most MAX_BODY bytes (DEC-340), and valid UTF-8 only (DEC-341), else upstream. */
async function bodyOf(fn: string, response: Response): Promise<string> {
  const reader = response.body?.getReader();
  const chunks: Uint8Array[] = [];
  let size = 0;
  for (
    let part = await reader?.read();
    part !== undefined && !part.done;
    part = await reader?.read()
  ) {
    size += part.value.byteLength;
    if (size > MAX_BODY) {
      await reader?.cancel();
      throw new BrasilInterfaceApiError("upstream", fn, `${fn}: the reply is over 32 MiB`, {
        rule: "C-ERR-2",
      });
    }
    chunks.push(part.value);
  }
  try {
    // A byte order mark stays in the text (DEC-341), so a body that starts with one does not parse.
    return new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(Buffer.concat(chunks));
  } catch (error) {
    throw new BrasilInterfaceApiError("upstream", fn, `${fn}: the reply is not UTF-8`, {
      rule: "C-ERR-2",
      cause: error,
    });
  }
}

/** A 400 the service sends for the value: `invalid_input`, naming the field and the rule (brasilApi.R2). */
export interface Refusal {
  readonly field: string;
  readonly rule: string;
}

/** GET with the C-NET-3 retries. Gives a 2xx or 404 reply, and raises for anything else. */
export async function get(
  client: Client,
  path: string,
  refusal?: Refusal,
  attempt = 0,
): Promise<Reply> {
  const wait = WAITS[attempt];
  let failure: BrasilInterfaceApiError;
  try {
    const reply = await request(client, path);
    if ((reply.status >= 200 && reply.status < 300) || reply.status === 404) {
      return reply;
    }
    failure =
      reply.status === 400 && refusal !== undefined
        ? new BrasilInterfaceApiError(
            "invalid_input",
            client.fn,
            `${client.fn}: refused by the service`,
            {
              rule: refusal.rule,
              field: refusal.field,
            },
          )
        : new BrasilInterfaceApiError("upstream", client.fn, `${client.fn}: HTTP ${reply.status}`, {
            rule: "C-ERR-2",
          });
    if (!RETRY_STATUS.includes(reply.status)) {
      throw failure;
    }
  } catch (error) {
    failure = error as BrasilInterfaceApiError;
    if (failure.kind !== "network" && failure.kind !== "timeout") {
      throw failure;
    }
  }
  if (wait === undefined) {
    throw failure;
  }
  await new Promise((resolve) => {
    setTimeout(resolve, wait);
  });
  return get(client, path, refusal, attempt + 1);
}

// A string, or a JSON number. A string is matched first, so a number inside one is not a token. The closing quote
// is optional: an unclosed string then takes the rest of the text, so matching never restarts inside it.
const JSON_TOKEN = /"(?:[^"\\]|\\.)*"?|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/gu;

/**
 * The body with each JSON number written as `{"<NUMBER_KEY>": "<its text>"}`, so JSON.parse keeps the digits of
 * `0.0000001` and of `1e-3` (brasilApi.R18). Only an object with that key is a number; a string never is.
 */
export function numbersAsText(text: string): string {
  return text.replace(JSON_TOKEN, (token) =>
    token.startsWith('"') ? token : `{"${NUMBER_KEY}":"${token}"}`,
  );
}

/** The JSON of a reply body, or undefined when it is not JSON: no reply shape accepts undefined. */
export function jsonOf(text: string, keepNumbers = false): unknown {
  try {
    return JSON.parse(keepNumbers ? numbersAsText(text) : text);
  } catch {
    return undefined;
  }
}

/** The record of a 2xx reply, or null for a 404 reply (C-NULL-1). Any other status raises (C-NET-3). */
export async function recordOr404<T>(
  client: Client,
  path: string,
  read: (raw: Item) => T,
  refusal?: Refusal,
): Promise<T | null> {
  const reply = await get(client, path, refusal);
  return reply.status === 404 ? null : read(new Item(client.fn, jsonOf(reply.text)));
}

/** The JSON of a 2xx reply. A 404 raises `not_found`. `keepNumbers` reads each number as its text (see numbersAsText). */
export async function getJson(
  client: Client,
  path: string,
  refusal?: Refusal,
  keepNumbers = false,
): Promise<unknown> {
  const reply = await get(client, path, refusal);
  if (reply.status === 404) {
    throw new BrasilInterfaceApiError("not_found", client.fn, `${client.fn}: HTTP 404`, {
      rule: "C-ERR-2",
    });
  }
  return jsonOf(reply.text, keepNumbers);
}
