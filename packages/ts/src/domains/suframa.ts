import { DIGITS, mod11, randomChars, randomIndex, weightedSum } from "../digits.js";
import { BrasilInterfaceError } from "../errors.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";

// 8 or 9 digits (R1). The 8-digit form is padded to 9 (R3). No separator is accepted (DEC-155).
const SHAPE: Shape = {
  separators: "",
  upper: false,
  pattern: /^[0-9]{8,9}$/u,
  rule: "suframa.R1",
  steps: {
    symbol: "suframa.R2",
    alphabet: "suframa.R1",
    length: "suframa.R1",
    chars: /[0-9]/u,
    size: 9,
  },
};
const WEIGHTS = [9, 8, 7, 6, 5, 4, 3, 2];

/** The check digit of the first 8 digits (R5). */
function checkDigit(body: string): string {
  return String(mod11(weightedSum(body, WEIGHTS)));
}

/** The 9-digit canonical form (R3): an 8-digit value gets one `0` on the left. */
function nine(digits: string): string {
  return digits.padStart(9, "0");
}

/**
 * Tells whether the value is a SUFRAMA registration: 8 or 9 digits after normalisation, no `00` prefix (R4), and
 * the check digit right (R5). Never throws because of the value; a non-string value gives `false`.
 */
export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  if (s === undefined) {
    return false;
  }
  const v = nine(s);
  return !v.startsWith("00") && v.charAt(8) === checkDigit(v.slice(0, 8));
}

/**
 * The 9-digit form, or `invalid_input` naming suframa.R4 for a `00` prefix (C-SIG-2). Does not check the check digit.
 */
function shaped(fn: string, value: string): string {
  const s = nine(canonicalOrThrow(fn, value, SHAPE));
  if (s.startsWith("00")) {
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value starts with 00`, {
      rule: "suframa.R4",
    });
  }
  return s;
}

/** Returns the 9-digit canonical form. Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape or a `00` prefix. */
export function format(value: string): string {
  return shaped("suframa.format", value);
}

/** Same result as {@link format}: the sources give no mask. */
export function parse(value: string): string {
  return shaped("suframa.parse", value);
}

/** A value that passes {@link isValid}. Test data only. */
export function generate(): string {
  const body = String(randomIndex(99) + 1).padStart(2, "0") + randomChars(6, DIGITS);
  return body + checkDigit(body);
}
