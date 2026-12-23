import { BrasilInterfaceError } from "../errors.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";

/** The parts of an ISBN-13, as {@link getInfo} returns them. */
export interface IsbnInfo {
  /** The canonical 13 digits (R8). */
  readonly canonical: string;
  /** `978` or `979` (R3, R8). */
  readonly prefix: string;
  /** The check digit, as text (R8). */
  readonly checkDigit: string;
}

// C-NORM-3: the hyphen and the space are removed. Thirteen ASCII digits remain (R1, R2). ISBN-10 is out (DEC-115).
const SHAPE: Shape = {
  separators: "- ",
  upper: false,
  pattern: /^[0-9]{13}$/u,
  rule: "isbn.R1",
  steps: { symbol: "isbn.R2", alphabet: "isbn.R2", length: "isbn.R1", chars: /[0-9]/u, size: 13 },
};

/** Tells whether the first three digits are a GS1 prefix of the ISBN system, 978 or 979 (R3). */
function prefixOk(s: string): boolean {
  return s.startsWith("978") || s.startsWith("979");
}

/** The check digit: the first 12 digits weighted 1 and 3 alternately from the left, then (10 − S mod 10) mod 10 (R4). */
function checkDigit(s: string): string {
  let sum = 0;
  for (let i = 0; i < 12; i += 1) {
    sum += (s.charCodeAt(i) - 48) * (i % 2 === 0 ? 1 : 3);
  }
  return String((10 - (sum % 10)) % 10);
}

/** Tells whether the value is an ISBN-13 with a GS1 prefix of 978 or 979 and the right check digit (R1 to R5). */
export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && prefixOk(s) && checkDigit(s) === s.slice(12);
}

/** The canonical 13 digits, or `invalid_input` for a wrong shape (R1, R2) or a prefix other than 978 or 979 (R3). */
function checked(fn: string, value: string): string {
  const s = canonicalOrThrow(fn, value, SHAPE);
  if (!prefixOk(s)) {
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: prefix is not 978 or 979`, {
      rule: "isbn.R3",
    });
  }
  return s;
}

/** Formats as the 13 digits, with no hyphens (R6). Checks the prefix (R3), not the check digit (C-SIG-2). Throws `invalid_input`. */
export function format(value: string): string {
  return checked("isbn.format", value);
}

/** Returns the 13-digit canonical form (R7). Checks the prefix (R3), not the check digit (C-SIG-2). Throws `invalid_input`. */
export function parse(value: string): string {
  return checked("isbn.parse", value);
}

/**
 * The canonical form, prefix and check digit of an ISBN-13. Throws `invalid_input` for a wrong shape or a prefix
 * other than 978 or 979 (R3), and `invalid_check_digit` when the prefix is right and the check digit is wrong (R4).
 */
export function getInfo(value: string): IsbnInfo {
  const s = canonicalOrThrow("isbn.getInfo", value, SHAPE);
  if (!prefixOk(s)) {
    throw new BrasilInterfaceError(
      "invalid_input",
      "isbn.getInfo",
      "isbn.getInfo: prefix is not 978 or 979",
      {
        rule: "isbn.R3",
      },
    );
  }
  if (checkDigit(s) !== s.slice(12)) {
    throw new BrasilInterfaceError(
      "invalid_check_digit",
      "isbn.getInfo",
      "isbn.getInfo: wrong check digit",
      {
        rule: "isbn.R4",
      },
    );
  }
  return { canonical: s, prefix: s.slice(0, 3), checkDigit: s.slice(12) };
}
