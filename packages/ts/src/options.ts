import { badArgument } from "./errors.js";

/** Strict or permissive check (conventions C-MODE-1). */
/** Which rule set a predicate applies: `"permissive"` (default) or `"strict"`. Strict accepts a subset of permissive (C-MODE-2). */
export type Mode = "permissive" | "strict";

/** The `mode` option. Absent means permissive. */
export function modeOf(fn: string, value: unknown): Mode {
  return choiceOf(fn, "mode", value, ["permissive", "strict"]);
}

/** An option with a closed set of values. Absent means the first. Any other is `invalid_argument` (C-OPT-2). */
export function choiceOf<T extends string>(
  fn: string,
  name: string,
  value: unknown,
  allowed: readonly [T, ...T[]],
): T {
  const choice = value === undefined ? allowed[0] : allowed.find((a) => a === value);
  if (choice === undefined) {
    throw badArgument(fn, name, `${name} must be ${allowed.join(" or ")}`);
  }
  return choice;
}

/** Whether a value is an object and not null, a list or another built-in. */
export function isRecord(value: unknown): value is object {
  return Object.prototype.toString.call(value) === "[object Object]";
}

/** Options that are not a plain object, or a key the function does not declare, are `invalid_argument` (C-OPT-1). */
export function rejectUndeclared(fn: string, declared: readonly string[], options: unknown): void {
  if (options === undefined) {
    return;
  }
  if (!isRecord(options)) {
    throw badArgument(fn, "options", "options must be an object");
  }
  for (const key of Object.keys(options)) {
    if (!declared.includes(key)) {
      throw badArgument(fn, key, `unknown option ${key}`);
    }
  }
}

/**
 * The argument after the last one of a function with no options: a JavaScript caller may think it has some.
 * A number passes, because `values.map(cnpj.format)` compiles and `map` passes the index (C-OPT-1).
 */
export function rejectExtra(fn: string, extra: unknown): void {
  if (extra !== undefined && typeof extra !== "number") {
    throw badArgument(fn, "options", "the function takes no options");
  }
}

/** A boolean option. Absent means false. Any other type is `invalid_argument`. */
export function flagOf(fn: string, name: string, value: unknown): boolean {
  if (value === undefined) {
    return false;
  }
  if (typeof value !== "boolean") {
    throw badArgument(fn, name, `${name} must be a boolean`);
  }
  return value;
}
