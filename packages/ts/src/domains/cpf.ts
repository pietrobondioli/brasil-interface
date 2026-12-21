import { BrasilInterfaceError } from "../errors.js";
import { allSame, DIGITS, mask, mod11, randomChars, valueAt, weightedSum } from "../digits.js";
import { type CpfRegionsKey, cpfRegions } from "../generated/data.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { flagOf, rejectExtra, rejectUndeclared } from "../options.js";

export interface FormatOptions {
  obfuscate?: boolean;
}

export interface GenerateOptions {
  formatted?: boolean;
}

export interface CpfInfo {
  fiscalRegion: string;
  states: string[];
}

const SHAPE: Shape = { separators: " .-", upper: false, pattern: /^[0-9]{11}$/u };
const MASK = "ddd.ddd.ddd-dd";
const W1 = [10, 9, 8, 7, 6, 5, 4, 3, 2];
const W2 = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2];

/** Both check digits match (R3, R4). Does not check the all-same rule. */
function checkDigitsOk(s: string): boolean {
  const dv1 = mod11(weightedSum(s.slice(0, 9), W1));
  const dv2 = mod11(weightedSum(s.slice(0, 10), W2));
  return dv1 === valueAt(s, 9) && dv2 === valueAt(s, 10);
}

function valid(s: string): boolean {
  return !allSame(s) && checkDigitsOk(s);
}

function build(): string {
  const base = randomChars(9, DIGITS);
  const dv1 = mod11(weightedSum(base, W1));
  return `${base}${dv1}${mod11(weightedSum(`${base}${dv1}`, W2))}`;
}

export function isValid(value: string): boolean;
export function isValid(value: string, extra?: unknown): boolean {
  rejectExtra("cpf.isValid", extra);
  const s = canonical(value, SHAPE);
  return s !== undefined && valid(s);
}

export function format(value: string, options?: FormatOptions): string {
  rejectUndeclared("cpf.format", ["obfuscate"], options);
  const obfuscate = flagOf("cpf.format", "obfuscate", options?.obfuscate);
  const s = canonicalOrThrow("cpf.format", value, SHAPE);
  return mask(MASK, obfuscate ? `***${s.slice(3, 9)}**` : s);
}

export function parse(value: string): string;
export function parse(value: string, extra?: unknown): string {
  rejectExtra("cpf.parse", extra);
  return canonicalOrThrow("cpf.parse", value, SHAPE);
}

export function generate(options?: GenerateOptions): string {
  rejectUndeclared("cpf.generate", ["formatted"], options);
  const formatted = flagOf("cpf.generate", "formatted", options?.formatted);
  let s = build();
  while (!valid(s)) {
    s = build();
  }
  return formatted ? mask(MASK, s) : s;
}

export function getInfo(value: string): CpfInfo;
export function getInfo(value: string, extra?: unknown): CpfInfo {
  rejectExtra("cpf.getInfo", extra);
  const s = canonicalOrThrow("cpf.getInfo", value, SHAPE);
  if (allSame(s)) {
    throw new BrasilInterfaceError(
      "invalid_input",
      "cpf.getInfo",
      "cpf.getInfo: all digits are the same",
    );
  }
  if (!checkDigitsOk(s)) {
    throw new BrasilInterfaceError(
      "invalid_check_digit",
      "cpf.getInfo",
      "cpf.getInfo: check digits do not match",
    );
  }
  // Canonical, so position 9 is a digit, and the R6 table lists all ten digits.
  const fiscalRegion = s.charAt(8) as CpfRegionsKey;
  return { fiscalRegion, states: [...cpfRegions[fiscalRegion]] };
}
