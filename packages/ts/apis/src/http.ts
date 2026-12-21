import { BrasilInterfaceApiError } from "./errors.js";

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
/** `URL` alone also takes `https:host`, `https:///host`, and spaces and line breaks. */
const WEB_ROOT = /^https?:\/\/[!-.0-~][!-~]*$/iu;
/** Printable ASCII and not only spaces: a line break would start another header. */
const USER_AGENT = /^ *[!-~][ -~]*$/u;
const FINAL_SLASH = /\/$/u;
const SECONDS = /^[0-9]+$/u;
const HTTP_DATE =
  /^[A-Z][a-z]{2}, [0-9]{2} [A-Z][a-z]{2} [0-9]{4} [0-9]{2}:[0-9]{2}:[0-9]{2} GMT$/u;

/** The client for a call, or `invalid_argument` for an option it does not have or a bad value. */
export function clientOf(fn: string, defaultUrl: string, options: ClientOptions = {}): Client {
  const bad = Object.keys(options).find((key) => !DECLARED.includes(key));
  if (bad !== undefined) {
    throw new BrasilInterfaceApiError("invalid_argument", fn, `${fn}: unknown option ${bad}`);
  }
  const {
    baseUrl = defaultUrl,
    timeout = DEFAULT_TIMEOUT,
    userAgent = `brasil-interface/${VERSION}`,
  } = options;
  if (typeof baseUrl !== "string" || typeof userAgent !== "string") {
    throw new BrasilInterfaceApiError(
      "invalid_argument",
      fn,
      `${fn}: baseUrl and userAgent must be strings`,
    );
  }
  if (!USER_AGENT.test(userAgent)) {
    throw new BrasilInterfaceApiError(
      "invalid_argument",
      fn,
      `${fn}: userAgent must be printable ASCII`,
    );
  }
  if (!(WEB_ROOT.test(baseUrl) && URL.canParse(baseUrl)) || new URL(baseUrl).port === "0") {
    throw new BrasilInterfaceApiError(
      "invalid_argument",
      fn,
      `${fn}: baseUrl must be an absolute http or https URL`,
    );
  }
  if (!Number.isSafeInteger(timeout) || timeout <= 0) {
    throw new BrasilInterfaceApiError(
      "invalid_argument",
      fn,
      `${fn}: timeout must be a whole number of milliseconds above 0`,
    );
  }
  return { fn, baseUrl: baseUrl.replace(FINAL_SLASH, ""), timeout, userAgent };
}

/** Milliseconds a `Retry-After` header asks for, or null for one in neither of its two forms. */
function retryAfterOf(header: string): number | null {
  if (SECONDS.test(header)) {
    return Number(header) * 1000;
  }
  return HTTP_DATE.test(header) ? Math.max(0, Date.parse(header) - Date.now()) : null;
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
      const retryAfter = retryAfterOf(response.headers.get("retry-after") ?? "");
      throw new BrasilInterfaceApiError("rate_limited", fn, `${fn}: HTTP 429`, { retryAfter });
    }
    return { status: response.status, text: await response.text() };
  } catch (error) {
    if (error instanceof BrasilInterfaceApiError) {
      throw error;
    }
    const kind = signal.aborted ? "timeout" : "network";
    throw new BrasilInterfaceApiError(kind, fn, `${fn}: ${kind}`, { cause: error });
  }
}

/** GET with the C-NET-3 retries. Gives a 2xx or 404 reply, and raises for anything else. */
export async function get(client: Client, path: string, attempt = 0): Promise<Reply> {
  const wait = WAITS[attempt];
  let failure: BrasilInterfaceApiError;
  try {
    const reply = await request(client, path);
    if ((reply.status >= 200 && reply.status < 300) || reply.status === 404) {
      return reply;
    }
    const message = `${client.fn}: HTTP ${reply.status}`;
    failure = new BrasilInterfaceApiError("upstream", client.fn, message);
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
  return get(client, path, attempt + 1);
}

/** The JSON of a reply body, or undefined when it is not JSON: no reply shape accepts undefined. */
export function jsonOf(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return undefined;
  }
}

/** The JSON of a 2xx reply. A 404 raises `not_found`. */
export async function getJson(client: Client, path: string): Promise<unknown> {
  const reply = await get(client, path);
  if (reply.status === 404) {
    throw new BrasilInterfaceApiError("not_found", client.fn, `${client.fn}: HTTP 404`);
  }
  return jsonOf(reply.text);
}

/** A reply body outside the shape the rules give. */
export function mismatch(fn: string): BrasilInterfaceApiError {
  return new BrasilInterfaceApiError("upstream", fn, `${fn}: the reply has an unknown shape`);
}
