import { DIGITS, randomChars } from "../digits.js";
import { BrasilInterfaceError } from "../errors.js";
import { bounded, canonical, type Shape } from "../normalise.js";

// Two letters A to Z, then six digits (R1, R2). A space separates; no check digit (R3).
const SHAPE: Shape = {
  separators: " ",
  upper: true,
  pattern: /^[A-Z]{2}[0-9]{6}$/u,
  rule: "passport.R1",
};
const LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
const SPACES = / /gu;
const SYMBOL = /[^\p{L}\p{N}]/u;
const DIGIT = /^[0-9]$/u;

/**
 * The rule a wrong value breaks. A symbol gives R2. Otherwise R1 is checked first: the length (8) and
 * the digits at positions 3 to 8. Then R2: the letters at positions 1 and 2.
 */
function brokenRule(value: unknown): string {
  const s = bounded(value);
  if (s === undefined) {
    return "passport.R1";
  }
  const bare = s.replace(SPACES, "");
  if (SYMBOL.test(bare)) {
    return "passport.R2";
  }
  const chars = [...bare];
  return chars.length !== 8 || !chars.slice(2).every((c) => DIGIT.test(c))
    ? "passport.R1"
    : "passport.R2";
}

function checked(fn: string, value: unknown): string {
  const s = canonical(value, SHAPE);
  if (s === undefined) {
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value has the wrong shape`, {
      rule: brokenRule(value),
    });
  }
  return s;
}

/** Tells whether the value is a passport number after normalisation. Never throws because of the value; a non-string value gives `false`. */
export function isValid(value: string): boolean {
  return canonical(value, SHAPE) !== undefined;
}

/** Returns the 8-character canonical form, with no mask (R5). Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape. */
export function format(value: string): string {
  return checked("passport.format", value);
}

/** Returns the 8-character canonical form (R5). Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape. */
export function parse(value: string): string {
  return checked("passport.parse", value);
}

/** Generates a number with two letters and six digits. **Test data only**: it can match a real passport. */
export function generate(): string {
  return `${randomChars(2, LETTERS)}${randomChars(6, DIGITS)}`;
}
