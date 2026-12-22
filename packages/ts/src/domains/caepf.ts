import { mask, weightedSum } from "../digits.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";

const SHAPE: Shape = {
  separators: " ./-",
  upper: false,
  pattern: /^[0-9]{14}$/u,
  rule: "caepf.R1",
  steps: {
    symbol: "caepf.R2",
    alphabet: "caepf.R2",
    length: "caepf.R1",
    chars: /[0-9]/u,
    size: 14,
  },
};
const W1 = [6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9];
const W2 = [5, 6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9];
const MASK = "ddd.ddd.ddd/ddd-dd";

/** A check digit from a sum mod 11: remainder 10 gives 0 (R4, R5). */
function dv(sum: number): number {
  const r = sum % 11;
  return r === 10 ? 0 : r;
}

/** R4 to R6: the two check digits, then positions 13-14 hold (dv1 × 10 + dv2 + 12) mod 100. */
function checksOk(s: string): boolean {
  const dv1 = dv(weightedSum(s, W1));
  const dv2 = dv(weightedSum(`${s.slice(0, 12)}${dv1}`, W2));
  return s.slice(12) === String((dv1 * 10 + dv2 + 12) % 100).padStart(2, "0");
}

/**
 * Tells whether the value has the shape and check digits of a CAEPF: 14 digits after normalisation,
 * with the two check digits right. Never throws because of the value; a non-string value gives `false`.
 */
export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && checksOk(s);
}

/**
 * Formats as `XXX.XXX.XXX/XXX-XX`. Throws {@link BrasilInterfaceError} (`invalid_input`) for a value
 * of the wrong shape. Does not check the check digits.
 */
export function format(value: string): string {
  return mask(MASK, canonicalOrThrow("caepf.format", value, SHAPE));
}

/**
 * Returns the 14-digit canonical form. Throws {@link BrasilInterfaceError} (`invalid_input`) for a
 * value of the wrong shape. Does not check the check digits.
 */
export function parse(value: string): string {
  return canonicalOrThrow("caepf.parse", value, SHAPE);
}
