// One conformance request to one response (tools/conformance/PROTOCOL.md).
// Only BrasilInterfaceApiError becomes `error`; anything else is `crash`.
import { BrasilInterfaceApiError } from "./errors.js";
import { registry } from "./generated/registry.js";

interface Request {
  fn: string;
  args?: unknown[];
  options?: Record<string, unknown>;
}

/** The options in this package's units: the protocol counts a timeout in seconds (C-NET-2). */
function nativeOptions({ timeout, ...rest }: Record<string, unknown>): Record<string, unknown> {
  return timeout === undefined ? rest : { ...rest, timeout: Number(timeout) * 1000 };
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
    return { returns: await entry.call(req.args ?? [], nativeOptions(req.options ?? {})) };
  } catch (e) {
    return e instanceof BrasilInterfaceApiError ? errorReply(e) : { crash: String(e) };
  }
}
