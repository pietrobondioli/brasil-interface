import { ALNUM_UPPER, mask, mod11, randomChars, valueAt, weightedSum } from "../digits.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { flagOf, rejectExtra, rejectUndeclared } from "../options.js";

export interface GenerateOptions {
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

export function isValid(value: string): boolean;
export function isValid(value: string, extra?: unknown): boolean {
  rejectExtra("cnpj.isValid", extra);
  const s = canonical(value, SHAPE);
  return s !== undefined && checkDigitsOk(s);
}

export function format(value: string): string;
export function format(value: string, extra?: unknown): string {
  rejectExtra("cnpj.format", extra);
  return mask(MASK, canonicalOrThrow("cnpj.format", value, SHAPE));
}

export function parse(value: string): string;
export function parse(value: string, extra?: unknown): string {
  rejectExtra("cnpj.parse", extra);
  return canonicalOrThrow("cnpj.parse", value, SHAPE);
}

export function generate(options?: GenerateOptions): string {
  rejectUndeclared("cnpj.generate", ["formatted"], options);
  const formatted = flagOf("cnpj.generate", "formatted", options?.formatted);
  const s = build();
  return formatted ? mask(MASK, s) : s;
}
