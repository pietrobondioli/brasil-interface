import { DIGITS, mask, mod11, randomChars, valueAt, weightedSum } from "../digits.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { flagOf, rejectExtra, rejectUndeclared } from "../options.js";

/** Options for {@link generate}. */
export interface GenerateOptions {
  /** Return `000.00000.00-0` instead of 11 digits. Default `false`. */
  formatted?: boolean;
}

const SHAPE: Shape = { separators: " .-", upper: false, pattern: /^[0-9]{11}$/u };
const MASK = "ddd.ddddd.dd-d";
const W = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

/** The check digit matches (R3-R5), and the value is not 00000000000 (R6). */
function valid(s: string): boolean {
  return s !== "00000000000" && mod11(weightedSum(s.slice(0, 10), W)) === valueAt(s, 10);
}

/**
 * Tells whether the value is a valid PIS/PASEP: 11 digits, not all zeros, and the check digit right.
 * Never throws because of the value; a non-string value gives `false`.
 */
export function isValid(value: string): boolean;
export function isValid(value: string, extra?: unknown): boolean {
  rejectExtra("pis.isValid", extra);
  const s = canonical(value, SHAPE);
  return s !== undefined && valid(s);
}

/**
 * Formats as `000.00000.00-0`. Checks the shape only, not the check digit.
 * Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape.
 */
export function format(value: string): string;
export function format(value: string, extra?: unknown): string {
  rejectExtra("pis.format", extra);
  return mask(MASK, canonicalOrThrow("pis.format", value, SHAPE));
}

/**
 * Returns the canonical form: 11 digits. Checks the shape only, not the check digit.
 * Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape.
 */
export function parse(value: string): string;
export function parse(value: string, extra?: unknown): string {
  rejectExtra("pis.parse", extra);
  return canonicalOrThrow("pis.parse", value, SHAPE);
}

/**
 * Generates a valid PIS. **Test data only**: a generated PIS can belong to a real person.
 */
export function generate(options?: GenerateOptions): string {
  rejectUndeclared("pis.generate", ["formatted"], options);
  const formatted = flagOf("pis.generate", "formatted", options?.formatted);
  let s = "";
  do {
    const base = randomChars(10, DIGITS);
    s = `${base}${mod11(weightedSum(base, W))}`;
  } while (!valid(s));
  return formatted ? mask(MASK, s) : s;
}
