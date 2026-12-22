import { DIGITS, randomChars, valueAt, weightedSum } from "../digits.js";
import { canonical, type Shape } from "../normalise.js";
import { rejectExtra } from "../options.js";

const SHAPE: Shape = { separators: " ", upper: false, pattern: /^[0-9]{9}(?:[0-9]{2})?$/u };
const W = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

/** Check digit of the 10 base digits (R6): (s * 10) mod 11, with 10 giving 0. */
function checkDigit(base: string): number {
  const r = (weightedSum(base, W) * 10) % 11;
  return r === 10 ? 0 : r;
}

/** Canonical 11 digits. A 9-digit historical code gets `00` on the left (R3). */
function padded(value: unknown): string | undefined {
  const s = canonical(value, SHAPE);
  return s?.length === 9 ? `00${s}` : s;
}

/**
 * Tells whether the value is a valid RENAVAM: 9 or 11 digits, with the check digit right.
 * A 9-digit value is padded with `00` on the left first. Never throws because of the value.
 */
export function isValid(value: string): boolean;
export function isValid(value: string, extra?: unknown): boolean {
  rejectExtra("renavam.isValid", extra);
  const s = padded(value);
  return s !== undefined && checkDigit(s.slice(0, 10)) === valueAt(s, 10);
}

/**
 * Generates a valid 11-digit RENAVAM. **Test data only**: a generated RENAVAM can belong to a real vehicle.
 */
export function generate(): string {
  const base = randomChars(10, DIGITS);
  return `${base}${checkDigit(base)}`;
}
