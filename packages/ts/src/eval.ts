// Eval program for conformance (tools/conformance/PROTOCOL.md): one JSON request per stdin line,
// one JSON response per stdout line. Only BrasilInterfaceError becomes `error`; anything else is `crash`.
import { createInterface } from "node:readline";
import { BrasilInterfaceError } from "./errors.js";
import { declaredOptions, registry } from "./generated/registry.js";
import { rejectUndeclared } from "./options.js";

interface Request {
  fn: string;
  args?: unknown[];
  options?: unknown;
}

function respond(line: string): unknown {
  try {
    const req = JSON.parse(line) as Request;
    const call = Object.hasOwn(registry, req.fn) ? registry[req.fn] : undefined;
    if (call === undefined) return { crash: `unknown function: ${req.fn}` };
    const options = req.options ?? {};
    rejectUndeclared(req.fn, declaredOptions[req.fn] ?? [], options);
    return { returns: call(req.args ?? [], options) };
  } catch (e) {
    if (e instanceof BrasilInterfaceError) return { error: { kind: e.kind, function: e.function } };
    return { crash: e instanceof Error ? (e.stack ?? e.message) : String(e) };
  }
}

for await (const line of createInterface({ input: process.stdin, crlfDelay: Infinity })) {
  if (line.trim() !== "") process.stdout.write(`${JSON.stringify(respond(line))}\n`);
}
