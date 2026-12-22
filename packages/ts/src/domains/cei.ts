import { mask, weightedSum } from "../digits.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";

const SHAPE: Shape = {
  separators: " ./-",
  upper: false,
  pattern: /^[0-9]{12}$/u,
  rule: "cei.R1",
  steps: { symbol: "cei.R2", alphabet: "cei.R2", length: "cei.R1", chars: /[0-9]/u, size: 12 },
};
const WEIGHTS = [7, 4, 1, 8, 5, 2, 1, 6, 3, 7, 4];
const MASK = "dd.ddd.ddddd/dd";

/** The check digit of the first 11 digits (R3). */
function checkDigit(s: string): string {
  const sum = weightedSum(s, WEIGHTS);
  const t = (Math.floor(sum / 10) % 10) + (sum % 10);
  return String((10 - (t % 10)) % 10);
}

/**
 * Tells whether the value has the shape and check digit of a CEI: 12 digits after normalisation, with
 * the last one right. Never throws because of the value; a non-string value gives `false`.
 */
export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && s.charAt(11) === checkDigit(s);
}

/**
 * Formats as `XX.XXX.XXXXX/XX`. Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of
 * the wrong shape. Does not check the check digit.
 */
export function format(value: string): string {
  return mask(MASK, canonicalOrThrow("cei.format", value, SHAPE));
}

/**
 * Returns the 12-digit canonical form. Throws {@link BrasilInterfaceError} (`invalid_input`) for a
 * value of the wrong shape. Does not check the check digit.
 */
export function parse(value: string): string {
  return canonicalOrThrow("cei.parse", value, SHAPE);
}
