import { BrasilInterfaceError } from "../errors.js";
import { allSame, DIGITS, mask, mod11, randomChars, valueAt, weightedSum } from "../digits.js";
import { type CpfRegionsKey, cpfRegions } from "../generated/data.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { flagOf, rejectUndeclared } from "../options.js";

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

const SHAPE: Shape = {
  separators: " .-",
  upper: false,
  pattern: /^[0-9]{11}$/u,
  rule: "cpf.R1",
  steps: { symbol: "cpf.R2", alphabet: "cpf.R1", length: "cpf.R1", chars: /[0-9]/u },
};
const MASK = "ddd.ddd.ddd-dd";
const W1 = [10, 9, 8, 7, 6, 5, 4, 3, 2];
const W2 = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2];

/** The rule of the first check digit that is wrong (R3, R4), or undefined when both match. */
function wrongDigitRule(s: string): string | undefined {
  if (mod11(weightedSum(s.slice(0, 9), W1)) !== valueAt(s, 9)) {
    return "cpf.R3";
  }
  if (mod11(weightedSum(s.slice(0, 10), W2)) !== valueAt(s, 10)) {
    return "cpf.R4";
  }
  return undefined;
}

/** Both check digits match (R3, R4). Does not check the all-same rule. */
function checkDigitsOk(s: string): boolean {
  return wrongDigitRule(s) === undefined;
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
export function isValid(value: string): boolean {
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
export function parse(value: string): string {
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
export function getInfo(value: string): CpfInfo {
  const s = canonicalOrThrow("cpf.getInfo", value, SHAPE);
  if (allSame(s)) {
    throw new BrasilInterfaceError(
      "invalid_input",
      "cpf.getInfo",
      "cpf.getInfo: all digits are the same",
      { rule: "cpf.R5" },
    );
  }
  const wrong = wrongDigitRule(s);
  if (wrong !== undefined) {
    throw new BrasilInterfaceError(
      "invalid_check_digit",
      "cpf.getInfo",
      "cpf.getInfo: check digits do not match",
      { rule: wrong },
    );
  }
  // Canonical, so position 9 is a digit, and the R6 table lists all ten digits.
  const fiscalRegion = s.charAt(8) as CpfRegionsKey;
  return { fiscalRegion, states: [...cpfRegions[fiscalRegion]] };
}
