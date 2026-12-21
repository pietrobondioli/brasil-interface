import { DIGITS, mask, mod11, randomChars, valueAt, weightedSum } from "../digits.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { flagOf, rejectExtra, rejectUndeclared } from "../options.js";

export interface GenerateOptions {
  formatted?: boolean;
}

const SHAPE: Shape = { separators: " .-", upper: false, pattern: /^[0-9]{11}$/u };
const MASK = "ddd.ddddd.dd-d";
const W = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

/** The check digit matches (R3-R5), and the value is not 00000000000 (R6). */
function valid(s: string): boolean {
  return s !== "00000000000" && mod11(weightedSum(s.slice(0, 10), W)) === valueAt(s, 10);
}

export function isValid(value: string): boolean;
export function isValid(value: string, extra?: unknown): boolean {
  rejectExtra("pis.isValid", extra);
  const s = canonical(value, SHAPE);
  return s !== undefined && valid(s);
}

export function format(value: string): string;
export function format(value: string, extra?: unknown): string {
  rejectExtra("pis.format", extra);
  return mask(MASK, canonicalOrThrow("pis.format", value, SHAPE));
}

export function parse(value: string): string;
export function parse(value: string, extra?: unknown): string {
  rejectExtra("pis.parse", extra);
  return canonicalOrThrow("pis.parse", value, SHAPE);
}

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
