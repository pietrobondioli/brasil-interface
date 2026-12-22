import { BrasilInterfaceError } from "./errors.js";

/** What normalisation keeps of one identifier, and the canonical form it must match (C-NORM-2..6). */
export interface Shape {
  /** Characters removed anywhere in the value (C-NORM-3). */
  readonly separators: string;
  /** Fold ASCII a-z to upper case before the check (C-NORM-5). */
  readonly upper: boolean;
  /** The canonical form, checked after folding. Use `[0-9]` for digits (C-NORM-4). */
  readonly pattern: RegExp;
  /** The domain's shape rule, e.g. `cpf.R1`, given on `invalid_input`. */
  readonly rule: string;
}

const MAX_CODE_POINTS = 256; // C-NORM-8

// Unicode White_Space (C-NORM-2), listed on purpose: String.prototype.trim also strips U+FEFF.
const WS = "\\t-\\r \\u0085\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000";
// The lookbehind starts a trailing run at its first space only. Without it a long run inside the text takes quadratic time.
const TRIM = new RegExp(`^[${WS}]+|(?<![${WS}])[${WS}]+$`, "gu");
const SPACES = new RegExp(`[${WS}]+`, "gu");

/** `s` without the C-NORM-2 spaces at its ends. */
export function trim(s: string): string {
  return s.replace(TRIM, "");
}

/** `trim`, then each run of spaces becomes one U+0020. */
export function collapse(s: string): string {
  return trim(s).replace(SPACES, " ");
}

/** `value` trimmed, or undefined when it is not a string or is over the cap (C-NORM-1, C-NORM-8). */
export function bounded(value: unknown): string | undefined {
  if (typeof value !== "string") {
    return undefined;
  }
  if (value.length > MAX_CODE_POINTS && [...value].length > MAX_CODE_POINTS) {
    return undefined;
  }
  return trim(value);
}

/**
 * The canonical form of `value`, or undefined when it is not a string, is longer than 256 code
 * points, or does not match the shape. Never throws.
 */
export function canonical(value: unknown, shape: Shape): string | undefined {
  const trimmed = bounded(value);
  if (trimmed === undefined) {
    return undefined;
  }
  const bare = [...trimmed].filter((c) => !shape.separators.includes(c)).join("");
  const folded = shape.upper ? bare.replace(/[a-z]/gu, (c) => c.toUpperCase()) : bare;
  return shape.pattern.test(folded) ? folded : undefined;
}

/** `canonical`, or `invalid_input` naming the function. */
export function canonicalOrThrow(fn: string, value: unknown, shape: Shape): string {
  const s = canonical(value, shape);
  if (s === undefined) {
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value has the wrong shape`, {
      rule: shape.rule,
    });
  }
  return s;
}
