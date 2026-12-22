import { BrasilInterfaceError } from "../errors.js";
import { allSame, DIGITS, mask, mod11, randomChars, valueAt, weightedSum } from "../digits.js";
import { type CpfRegionsKey, cpfRegions } from "../generated/data.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { flagOf, rejectExtra, rejectUndeclared } from "../options.js";

/** Options for {@link format}. */
export interface FormatOptions {
  /** Hide the first three and the last two digits: `***.456.789-**`. Default `false`. */
  obfuscate?: boolean;
}

/** Options for {@link generate}. */
export interface GenerateOptions {
  /** Return `000.000.000-00` instead of 11 digits. Default `false`. */
  formatted?: boolean;
}

/** What {@link getInfo} returns for a valid CPF. */
export interface CpfInfo {
  /** The 9th digit: the fiscal region of the CPF. */
  fiscalRegion: string;
  /** The UFs of that fiscal region. */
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

/**
 * Tells whether the value is a valid CPF: 11 digits, not all the same, and both check digits right.
 * Never throws because of the value; a non-string value gives `false`.
 */
export function isValid(value: string): boolean;
export function isValid(value: string, extra?: unknown): boolean {
  rejectExtra("cpf.isValid", extra);
  const s = canonical(value, SHAPE);
  return s !== undefined && valid(s);
}

/**
 * Formats as `000.000.000-00`. Checks the shape only, not the check digits.
 * Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape.
 */
export function format(value: string, options?: FormatOptions): string {
  rejectUndeclared("cpf.format", ["obfuscate"], options);
  const obfuscate = flagOf("cpf.format", "obfuscate", options?.obfuscate);
  const s = canonicalOrThrow("cpf.format", value, SHAPE);
  return mask(MASK, obfuscate ? `***${s.slice(3, 9)}**` : s);
}

/**
 * Returns the canonical form: 11 digits. Checks the shape only, not the check digits.
 * Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape.
 */
export function parse(value: string): string;
export function parse(value: string, extra?: unknown): string {
  rejectExtra("cpf.parse", extra);
  return canonicalOrThrow("cpf.parse", value, SHAPE);
}

/**
 * Generates a valid CPF. **Test data only**: a generated CPF can belong to a real person.
 * The 9 base digits are random; the result passes {@link isValid}.
 */
export function generate(options?: GenerateOptions): string {
  rejectUndeclared("cpf.generate", ["formatted"], options);
  const formatted = flagOf("cpf.generate", "formatted", options?.formatted);
  let s = build();
  while (!valid(s)) {
    s = build();
  }
  return formatted ? mask(MASK, s) : s;
}

/**
 * Fiscal region and its UFs of a valid CPF. Throws for an invalid value; never returns partial info.
 */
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
