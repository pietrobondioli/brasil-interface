import { ALNUM_UPPER, mask, mod11, randomChars, valueAt, weightedSum } from "../digits.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { flagOf, rejectExtra, rejectUndeclared } from "../options.js";

/** Options for {@link generate}. */
export interface GenerateOptions {
  /** Return `AA.AAA.AAA/AAAA-DD` instead of 14 characters. Default `false`. */
  formatted?: boolean;
}

const SHAPE: Shape = { separators: " ./-", upper: true, pattern: /^[0-9A-Z]{12}[0-9]{2}$/u };
const MASK = "dd.ddd.ddd/dddd-dd";
const W1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
const W2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

/** Both check digits match (R5, R6). CNPJ has no all-same rule. */
function checkDigitsOk(s: string): boolean {
  const dv1 = mod11(weightedSum(s.slice(0, 12), W1));
  const dv2 = mod11(weightedSum(s.slice(0, 13), W2));
  return dv1 === valueAt(s, 12) && dv2 === valueAt(s, 13);
}

function build(): string {
  const base = randomChars(12, ALNUM_UPPER);
  const dv1 = mod11(weightedSum(base, W1));
  return `${base}${dv1}${mod11(weightedSum(`${base}${dv1}`, W2))}`;
}

/**
 * Tells whether the value is a valid CNPJ, numeric or alphanumeric (since 07/2026). Both check digits must match.
 * Never throws because of the value; a non-string value gives `false`.
 */
export function isValid(value: string): boolean;
export function isValid(value: string, extra?: unknown): boolean {
  rejectExtra("cnpj.isValid", extra);
  const s = canonical(value, SHAPE);
  return s !== undefined && checkDigitsOk(s);
}

/**
 * Formats as `AA.AAA.AAA/AAAA-DD`. Checks the shape only, not the check digits.
 * Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape.
 */
export function format(value: string): string;
export function format(value: string, extra?: unknown): string {
  rejectExtra("cnpj.format", extra);
  return mask(MASK, canonicalOrThrow("cnpj.format", value, SHAPE));
}

/**
 * Returns the canonical form: 14 characters, upper case. Checks the shape only, not the check digits.
 * Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape.
 */
export function parse(value: string): string;
export function parse(value: string, extra?: unknown): string {
  rejectExtra("cnpj.parse", extra);
  return canonicalOrThrow("cnpj.parse", value, SHAPE);
}

/**
 * Generates a valid alphanumeric CNPJ. **Test data only**: a generated CNPJ can belong to a real company.
 */
export function generate(options?: GenerateOptions): string {
  rejectUndeclared("cnpj.generate", ["formatted"], options);
  const formatted = flagOf("cnpj.generate", "formatted", options?.formatted);
  const s = build();
  return formatted ? mask(MASK, s) : s;
}
