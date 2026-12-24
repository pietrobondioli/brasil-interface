import { DIGITS, mask, randomChars } from "../digits.js";
import { BrasilInterfaceError } from "../errors.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { flagOf, rejectUndeclared } from "../options.js";

/** What {@link getInfo} returns for a valid number. Every field is text, leading zeros kept (R11). */
export interface LegalProcessInfo {
  sequence: string;
  checkDigits: string;
  year: string;
  branch: string;
  court: string;
  unit: string;
}

/** Options for {@link generate}. */
export interface GenerateOptions {
  /** Return `NNNNNNN-DD.AAAA.J.TR.OOOO` instead of 20 digits. Default `false`. */
  formatted?: boolean;
}

// Separators (C-NORM-3): hyphen, dot and space. `/` is not a separator.
const SHAPE: Shape = {
  separators: "-. ",
  upper: false,
  pattern: /^[0-9]{20}$/u,
  rule: "legalProcess.R1",
  steps: {
    symbol: "legalProcess.R2",
    alphabet: "legalProcess.R1",
    length: "legalProcess.R1",
    chars: /[0-9]/u,
  },
};
const MASK = "ddddddd-dd.dddd.d.dd.dddd";

/** Mod 97 of a digit string, one digit at a time, so the number never leaves safe integer range. */
function mod97(digits: string): number {
  let r = 0;
  for (const c of digits) {
    r = (r * 10 + (c.charCodeAt(0) - 48)) % 97;
  }
  return r;
}

/** The check (R4): NNNNNNN AAAA J TR OOOO DD read as one number, mod 97 equals 1. */
function valid(s: string): boolean {
  return mod97(`${s.slice(0, 7)}${s.slice(9)}${s.slice(7, 9)}`) === 1;
}

/**
 * Tells whether the value is a CNJ process number with correct check digits (R1-R6). Never throws
 * because of the value; a non-string value gives `false`.
 */
export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && valid(s);
}

/**
 * Formats as `NNNNNNN-DD.AAAA.J.TR.OOOO`. Checks the shape only, not the check digits (R8).
 * Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape.
 */
export function format(value: string): string {
  return mask(MASK, canonicalOrThrow("legalProcess.format", value, SHAPE));
}

/**
 * Returns the canonical form: 20 digits, no separators (R10). Checks the shape only, not the check digits.
 * Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape.
 */
export function parse(value: string): string {
  return canonicalOrThrow("legalProcess.parse", value, SHAPE);
}

/**
 * Splits a valid number into its parts (R11). Throws for an invalid value and never returns partial info:
 * `invalid_input` for the wrong shape, `invalid_check_digit` when the mod 97 check fails (R12). It does not look up
 * the segment or the court (R13).
 */
export function getInfo(value: string): LegalProcessInfo {
  const s = canonicalOrThrow("legalProcess.getInfo", value, SHAPE);
  if (!valid(s)) {
    throw new BrasilInterfaceError(
      "invalid_check_digit",
      "legalProcess.getInfo",
      "legalProcess.getInfo: check digits do not match",
      { rule: "legalProcess.R4" },
    );
  }
  return {
    sequence: s.slice(0, 7),
    checkDigits: s.slice(7, 9),
    year: s.slice(9, 13),
    branch: s.slice(13, 14),
    court: s.slice(14, 16),
    unit: s.slice(16, 20),
  };
}

/**
 * Generates a number with correct check digits (R3, R4): the 18 base digits are uniform random, and DD
 * is 98 minus the remainder. **Test data only**: a generated number can match a real case.
 */
export function generate(options?: GenerateOptions): string {
  rejectUndeclared("legalProcess.generate", ["formatted"], options);
  const formatted = flagOf("legalProcess.generate", "formatted", options?.formatted);
  const base = randomChars(18, DIGITS);
  const dd = String(98 - mod97(`${base}00`)).padStart(2, "0");
  const s = `${base.slice(0, 7)}${dd}${base.slice(7)}`;
  return formatted ? mask(MASK, s) : s;
}
