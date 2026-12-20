import { BrasilInterfaceError } from "../errors.js";
import { ALNUM_UPPER, mask, mod11, randomChars, valueAt, weightedSum } from "../digits.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { flagOf } from "../options.js";

export interface GenerateOptions {
  formatted?: boolean;
}

export interface CnpjInfo {
  root: string;
  branch: string;
  checkDigits: string;
}

const SHAPE: Shape = { separators: " ./-", upper: true, pattern: /^[0-9A-Z]{12}[0-9]{2}$/ };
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

export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && checkDigitsOk(s);
}

export function format(value: string): string {
  return mask(MASK, canonicalOrThrow("cnpj.format", value, SHAPE));
}

export function parse(value: string): string {
  return canonicalOrThrow("cnpj.parse", value, SHAPE);
}

export function generate(options?: GenerateOptions): string {
  const formatted = flagOf("cnpj.generate", options?.formatted);
  let s = build();
  while (!checkDigitsOk(s)) s = build();
  return formatted ? mask(MASK, s) : s;
}

export function getInfo(value: string): CnpjInfo {
  const s = canonicalOrThrow("cnpj.getInfo", value, SHAPE);
  if (!checkDigitsOk(s)) {
    throw new BrasilInterfaceError(
      "invalid_check_digit",
      "cnpj.getInfo",
      "cnpj.getInfo: check digits do not match",
    );
  }
  return { root: s.slice(0, 8), branch: s.slice(8, 12), checkDigits: s.slice(12) };
}
