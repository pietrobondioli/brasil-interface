import { DIGITS, randomChars } from "../digits.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";

// Two letters A to Z, then six digits (R1, R2). A space separates; no check digit (R3).
const SHAPE: Shape = {
  separators: " ",
  upper: true,
  pattern: /^[A-Z]{2}[0-9]{6}$/u,
  rule: "passport.R2",
  steps: {
    symbol: "passport.R2",
    alphabet: "passport.R2",
    length: "passport.R1",
    chars: /[A-Z0-9]/u,
    size: 8,
  },
};
const LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";

/** Tells whether the value is a passport number after normalisation. Never throws because of the value; a non-string value gives `false`. */
export function isValid(value: string): boolean {
  return canonical(value, SHAPE) !== undefined;
}

/** Returns the 8-character canonical form, with no mask (R5). Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape. */
export function format(value: string): string {
  return canonicalOrThrow("passport.format", value, SHAPE);
}

/** Returns the 8-character canonical form (R5). Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape. */
export function parse(value: string): string {
  return canonicalOrThrow("passport.parse", value, SHAPE);
}

/** Generates a number with two letters and six digits. **Test data only**: it can match a real passport. */
export function generate(): string {
  return `${randomChars(2, LETTERS)}${randomChars(6, DIGITS)}`;
}
