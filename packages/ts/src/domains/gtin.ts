import { BrasilInterfaceError } from "../errors.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";

/** The parts of a GTIN, as {@link getInfo} returns them. */
export interface GtinInfo {
  /** `GTIN-8`, `GTIN-12`, `GTIN-13` or `GTIN-14`, by length (R5). */
  readonly type: string;
  /** The canonical digits (R5). */
  readonly value: string;
  /** The check digit, as text (R5). */
  readonly checkDigit: string;
}

// C-NORM-3: only the space is removed. Eight, twelve, thirteen or fourteen ASCII digits remain (R1).
const SHAPE: Shape = {
  separators: " ",
  upper: false,
  pattern: /^(?:[0-9]{8}|[0-9]{12,14})$/u,
  rule: "gtin.R1",
};

/** The check digit of the data digits: weights 3 and 1 from the right, then (10 − S mod 10) mod 10 (R2, R3). */
function checkDigit(data: string): string {
  let sum = 0;
  for (let i = 0; i < data.length; i += 1) {
    const weight = (data.length - i) % 2 === 1 ? 3 : 1;
    sum += (data.charCodeAt(i) - 48) * weight;
  }
  return String((10 - (sum % 10)) % 10);
}

/**
 * Tells whether the value has 8, 12, 13 or 14 digits after normalisation and the right check digit.
 * Never throws because of the value.
 */
export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && checkDigit(s.slice(0, -1)) === s.slice(-1);
}

/**
 * The type, canonical value and check digit of a valid GTIN. Throws `invalid_input` for a wrong length
 * (R1), and `invalid_check_digit` when the length is right and the check digit is wrong (R3).
 */
export function getInfo(value: string): GtinInfo {
  const s = canonicalOrThrow("gtin.getInfo", value, SHAPE);
  const digit = s.slice(-1);
  if (checkDigit(s.slice(0, -1)) !== digit) {
    throw new BrasilInterfaceError(
      "invalid_check_digit",
      "gtin.getInfo",
      "gtin.getInfo: wrong check digit",
      {
        rule: "gtin.R3",
      },
    );
  }
  return { type: `GTIN-${s.length}`, value: s, checkDigit: digit };
}
