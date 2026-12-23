import { badArgument } from "./errors.js";

/** Strict or permissive check (conventions C-MODE-1). */
/** Which rule set a predicate applies: `"permissive"` (default) or `"strict"`. Strict accepts a subset of permissive (C-MODE-2). */
export type Mode = "permissive" | "strict";

/** The `mode` option. Absent means permissive. */
export function modeOf(fn: string, value: unknown): Mode {
  return choiceOf(fn, "mode", value, ["permissive", "strict"]);
}

/** Absent means not given: `undefined`, or `null` (DEC-334). */
export function isAbsent(value: unknown): value is undefined | null {
  return value === undefined || value === null;
}

/** An option with a closed set of values. Absent means the first. Any other is `invalid_argument` (C-OPT-2). */
export function choiceOf<T extends string>(
  fn: string,
  name: string,
  value: unknown,
  allowed: readonly [T, ...T[]],
): T {
  const choice = isAbsent(value) ? allowed[0] : allowed.find((a) => a === value);
  if (choice === undefined) {
    throw badArgument(fn, name, "C-OPT-2", `${name} must be ${allowed.join(" or ")}`);
  }
  return choice;
}

/** Whether a value is an object and not null, a list or another built-in. */
export function isRecord(value: unknown): value is object {
  return Object.prototype.toString.call(value) === "[object Object]";
}

/** Options that are not a plain object, or a key the function does not declare, are `invalid_argument` (C-OPT-1). `null` means no options. */
export function rejectUndeclared(fn: string, declared: readonly string[], options: unknown): void {
  if (isAbsent(options)) {
    return;
  }
  if (!isRecord(options)) {
    throw badArgument(fn, "options", "C-OPT-1", "options must be an object");
  }
  for (const key of Object.keys(options)) {
    if (!declared.includes(key)) {
      throw badArgument(fn, key, "C-OPT-1", `unknown option ${key}`);
    }
  }
}

/** A boolean option. Absent means false. Any other type is `invalid_argument`. */
export function flagOf(fn: string, name: string, value: unknown, rule = "C-OPT-2"): boolean {
  if (isAbsent(value)) {
    return false;
  }
  if (typeof value !== "boolean") {
    throw badArgument(fn, name, rule, `${name} must be a boolean`);
  }
  return value;
}
