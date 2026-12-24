import { ALNUM_UPPER, mask, mod11, randomChars, valueAt, weightedSum } from "../digits.js";
import { BrasilInterfaceError } from "../errors.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { flagOf, rejectUndeclared } from "../options.js";

/** Options for {@link generate}. */
export interface GenerateOptions {
  /** Return `AA.AAA.AAA/AAAA-DD` instead of 14 characters. Default `false`. */
  formatted?: boolean;
}

const SHAPE: Shape = {
  separators: " ./-",
  upper: true,
  pattern: /^[0-9A-Z]{12}[0-9]{2}$/u,
  rule: "cnpj.R1",
  steps: { symbol: "cnpj.R2", alphabet: "cnpj.R1", length: "cnpj.R1", chars: /[0-9A-Z]/u },
};
const MASK = "dd.ddd.ddd/dddd-dd";
const W1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
const W2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

/** The rule of the first wrong check digit (R5, then R6), or undefined when both match. CNPJ has no all-same rule. */
function wrongDigitRule(s: string): string | undefined {
  if (mod11(weightedSum(s.slice(0, 12), W1)) !== valueAt(s, 12)) {
    return "cnpj.R5";
  }
  if (mod11(weightedSum(s.slice(0, 13), W2)) !== valueAt(s, 13)) {
    return "cnpj.R6";
  }
  return undefined;
}

/** What {@link getInfo} returns for a valid CNPJ. */
export interface CnpjInfo {
  /** Positions 1-8, upper case. */
  root: string;
  /** Positions 9-12, upper case. */
  branch: string;
  /** Positions 13-14: the two check digits. */
  checkDigits: string;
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
export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && wrongDigitRule(s) === undefined;
}

/**
 * Formats as `AA.AAA.AAA/AAAA-DD`. Checks the shape only, not the check digits.
 * Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape.
 */
export function format(value: string): string {
  return mask(MASK, canonicalOrThrow("cnpj.format", value, SHAPE));
}

/**
 * Returns the canonical form: 14 characters, upper case. Checks the shape only, not the check digits.
 * Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape.
 */
export function parse(value: string): string {
  return canonicalOrThrow("cnpj.parse", value, SHAPE);
}

/**
 * Root, branch and check digits of a valid CNPJ (R12). Throws for an invalid value and never returns partial info:
 * `invalid_input` for the wrong shape, `invalid_check_digit` when R5 or R6 fails.
 */
export function getInfo(value: string): CnpjInfo {
  const s = canonicalOrThrow("cnpj.getInfo", value, SHAPE);
  const rule = wrongDigitRule(s);
  if (rule !== undefined) {
    throw new BrasilInterfaceError(
      "invalid_check_digit",
      "cnpj.getInfo",
      "cnpj.getInfo: check digits do not match",
      {
        rule,
      },
    );
  }
  return { root: s.slice(0, 8), branch: s.slice(8, 12), checkDigits: s.slice(12) };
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
