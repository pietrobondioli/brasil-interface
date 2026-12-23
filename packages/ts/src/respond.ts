// One conformance request to one response (tools/conformance/PROTOCOL.md).
// Only BrasilInterfaceError becomes `error`; anything else is `crash`.
import { BrasilInterfaceError } from "./errors.js";
import { registry } from "./generated/registry.js";
import { rejectUndeclared } from "./options.js";

interface Request {
  fn: string;
  args?: unknown[];
  options?: unknown;
}

export function respond(line: string): unknown {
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
    rejectUndeclared(req.fn, entry.options, options);
    return { returns: entry.call(args, options) };
  } catch (e) {
    if (e instanceof BrasilInterfaceError) {
      const { kind, function: fn, message, rule, field } = e;
      return { error: { kind, function: fn, message, rule, field } };
    }
    return { crash: String((e as Error).stack ?? e) };
  }
}
