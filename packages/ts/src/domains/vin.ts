import { canonical, type Shape } from "../normalise.js";
import { type Mode, modeOf, rejectUndeclared } from "../options.js";

/** Options for {@link isValid}. */
export interface IsValidOptions {
  /** `"permissive"` (default) checks R1 to R4. `"strict"` also checks the 9th-position check digit (vin.R6). */
  mode?: Mode;
}

// 17 characters of the VIN alphabet, after upper-casing (R1, R2). I, O and Q are not used.
const SHAPE: Shape = {
  separators: " ",
  upper: true,
  pattern: /^[A-HJ-NPR-Z0-9]{17}$/u,
  rule: "vin.R1",
};
// Model year codes for position 10 (R4): no U, Z or 0.
const YEAR_CODES = "ABCDEFGHJKLMNPRSTVWXY123456789";
// Position weights (R7). Position 9 has weight 0.
const WEIGHTS = [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2];
// Value of each letter (R8). A digit is its own value.
const LETTER_VALUES = new Map<string, number>([
  ["A", 1],
  ["B", 2],
  ["C", 3],
  ["D", 4],
  ["E", 5],
  ["F", 6],
  ["G", 7],
  ["H", 8],
  ["J", 1],
  ["K", 2],
  ["L", 3],
  ["M", 4],
  ["N", 5],
  ["P", 7],
  ["R", 9],
  ["S", 2],
  ["T", 3],
  ["U", 4],
  ["V", 5],
  ["W", 6],
  ["X", 7],
  ["Y", 8],
  ["Z", 9],
]);

/** The value of one canonical character (R8). */
function charValue(c: string): number {
  return LETTER_VALUES.get(c) ?? Number(c);
}

/** The check digit of the 17 characters (R7): the weighted sum mod 11, with 10 giving `X`. */
function checkDigit(s: string): string {
  const r = WEIGHTS.reduce((sum, w, i) => sum + charValue(s.charAt(i)) * w, 0) % 11;
  return r === 10 ? "X" : String(r);
}

/**
 * Tells whether the value is a VIN: 17 characters, a model year code in position 10 (R3, R4), and
 * in `strict` mode the check digit in position 9 (R6). Never throws because of the value; a
 * non-string value gives `false`. An unknown `mode` throws `invalid_argument`.
 */
export function isValid(value: string, options?: IsValidOptions): boolean {
  rejectUndeclared("vin.isValid", ["mode"], options);
  const mode = modeOf("vin.isValid", options?.mode);
  const s = canonical(value, SHAPE);
  if (s === undefined || !YEAR_CODES.includes(s.charAt(9))) {
    return false;
  }
  return mode === "permissive" || s.charAt(8) === checkDigit(s);
}
