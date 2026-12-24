// One conformance request to one response (tools/conformance/PROTOCOL.md).
// Only BrasilInterfaceApiError becomes `error`; anything else is `crash`.
import { BrasilInterfaceApiError } from "./errors.js";
import { registry } from "./generated/registry.js";

interface Request {
  fn: string;
  args?: unknown[];
  options?: unknown;
}

/** The options in this package's units: the protocol counts a timeout in seconds (C-NET-2). A wrong type passes as it is. */
function nativeOptions(options: unknown): unknown {
  const timeout = (options as { timeout?: unknown } | null)?.timeout;
  // Capped at the largest number, so a huge timeout in seconds stays a valid number of milliseconds.
  return typeof timeout === "number"
    ? { ...(options as object), timeout: Math.min(timeout * 1000, Number.MAX_VALUE) }
    : options;
}

function errorReply(e: BrasilInterfaceApiError): unknown {
  const { kind, function: fn, message, rule, field, retryAfter } = e;
  const wait = retryAfter === null ? {} : { retryAfter: Math.round(retryAfter / 1000) };
  return { error: { kind, function: fn, message, rule, field, ...wait } };
}

export async function respond(line: string): Promise<unknown> {
  try {
    const req = JSON.parse(line) as Request;
    const entry = Object.hasOwn(registry, req.fn) ? registry[req.fn] : undefined;
    if (entry === undefined) {
      return { crash: `unknown function: ${req.fn}` };
    }
    const { args = [], options = {} } = req;
    if (args.length > entry.params) {
      return { refused: `${req.fn} takes ${entry.params} arguments, got ${args.length}` };
    }
    return { returns: await entry.call(args, nativeOptions(options)) };
  } catch (e) {
    return e instanceof BrasilInterfaceApiError ? errorReply(e) : { crash: String(e) };
  }
}
