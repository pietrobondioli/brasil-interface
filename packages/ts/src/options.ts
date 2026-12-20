import { BrasilInterfaceError } from "./errors.js";

/** Strict or permissive check (conventions C-MODE-1). */
export type Mode = "permissive" | "strict";

/** The `mode` option. Absent means permissive. Any other value is `invalid_argument` (C-OPT-2). */
export function modeOf(fn: string, value: unknown): Mode {
  if (value === undefined || value === "permissive") {
    return "permissive";
  }
  if (value === "strict") {
    return "strict";
  }
  throw new BrasilInterfaceError(
    "invalid_argument",
    fn,
    `${fn}: mode must be "permissive" or "strict"`,
  );
}

/** Any option key the function does not declare is `invalid_argument` (C-OPT-1). */
export function rejectUndeclared(fn: string, declared: readonly string[], options: unknown): void {
  if (typeof options !== "object" || options === null) {
    return;
  }
  for (const key of Object.keys(options)) {
    if (!declared.includes(key)) {
      throw new BrasilInterfaceError("invalid_argument", fn, `${fn}: unknown option ${key}`);
    }
  }
}

/** A boolean option. Absent means false. Any other type is `invalid_argument`. */
export function flagOf(fn: string, value: unknown): boolean {
  if (value === undefined) {
    return false;
  }
  if (typeof value !== "boolean") {
    throw new BrasilInterfaceError("invalid_argument", fn, `${fn}: option must be a boolean`);
  }
  return value;
}
