import { badArgument, badInput } from "./errors.js";

// Unicode White_Space (C-NORM-2), listed on purpose: String.prototype.trim also strips U+FEFF.
const WS = "\\t-\\r \\u0085\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000";
// The lookbehind starts a trailing run at its first space only. Without it a long run inside the text takes quadratic time.
const TRIM = new RegExp(`^[${WS}]+|(?<![${WS}])[${WS}]+$`, "gu");
const UFS = new Set(
  "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split(" "),
);
// Checked before folding: toUpperCase would turn U+017F into S.
const TWO_LETTERS = /^[A-Za-z]{2}$/u;
const SEVEN_DIGITS = /^[0-9]{7}$/u;

/** `value` without the C-NORM-2 spaces at its ends, or an empty string when it is not a string. */
export function trimmed(value: unknown): string {
  return typeof value === "string" ? value.replace(TRIM, "") : "";
}

/** C-NORM-8: at most 256 code points, counted before trim. A value that is not a string is left to the caller. */
export function withinCap(value: unknown): boolean {
  return typeof value !== "string" || [...value].length <= 256;
}

const LONE_SURROGATE = /\p{Cs}/u;

/** False when the text holds a lone surrogate, which is not text (C-NORM-1). */
export function wellFormed(value: string): boolean {
  return !LONE_SURROGATE.test(value);
}

/**
 * The text of an identifier, or an error: over 256 code points (C-NORM-8, checked first, DEC-345), or not a string, or a
 * lone surrogate (C-NORM-1, `invalid_input`). The kind of the length error is `invalid_input`; a caller whose malformed
 * value is `invalid_argument` checks `withinCap` first (DEC-345).
 */
export function textOf(fn: string, field: string, rule: string, value: unknown): string {
  if (!withinCap(value)) {
    throw badInput(fn, field, "C-NORM-8", `${field} is over 256 code points`);
  }
  if (typeof value !== "string" || !wellFormed(value)) {
    throw badInput(fn, field, rule, `${field} is not valid text`);
  }
  return value;
}

/** The canonical UF, or `invalid_argument` (C-NORM-9). */
export function ufOf(fn: string, value: unknown): string {
  const code = trimmed(value);
  const uf = code.toUpperCase();
  if (!(TWO_LETTERS.test(code) && UFS.has(uf))) {
    throw badArgument(fn, "uf", "C-NORM-9", "uf is not one of the 27 codes");
  }
  return uf;
}

/** A code of seven ASCII digits, or `invalid_argument` (ibge.R2); `invalid_input` for a value that is not text. */
export function codeOf(fn: string, value: unknown): string {
  if (!withinCap(value)) {
    throw badArgument(fn, "code", "C-NORM-8", "code is over 256 code points");
  }
  const code = trimmed(textOf(fn, "code", "C-NORM-1", value));
  if (!SEVEN_DIGITS.test(code)) {
    throw badArgument(fn, "code", "ibge.R2", "code is not 7 digits");
  }
  return code;
}
