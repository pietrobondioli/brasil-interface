import { mask, keyCheckDigit } from "../digits.js";
import { BrasilInterfaceError } from "../errors.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";

/** What {@link getInfo} returns for a valid NF-e access key (R6, R7). */
export interface NfeKeyInfo {
  /** Positions 1-2: the IBGE code of the UF of the issuer (cUF). */
  uf: string;
  /** Positions 3-6 (AAMM) as `YYYY-MM`, with the year read as `20AA`. */
  yearMonth: string;
  /** Positions 7-20: the issuer CNPJ (alphanumeric from July 2026), or a CPF in some documents. */
  issuer: string;
  /** Positions 21-22: the model of the document (55 NF-e, 65 NFC-e, and so on). */
  model: string;
  /** Positions 23-25. */
  series: string;
  /** Positions 26-34. */
  number: string;
  /** Position 35: the type of emission. */
  emissionType: string;
  /** Positions 36-43: the numeric code. */
  numericCode: string;
  /** Position 44: the check digit (R5). */
  checkDigit: string;
}

// C-NORM-4 digits; positions 7-18 may be upper-case letters (R4). Folding first makes a-z valid there (R3).
const SHAPE: Shape = {
  separators: " ",
  upper: true,
  pattern: /^[0-9]{6}[A-Z0-9]{12}[0-9]{26}$/u,
  rule: "nfeKey.R4",
  steps: {
    symbol: "nfeKey.R2",
    alphabet: "nfeKey.R4",
    length: "nfeKey.R1",
    chars: /[0-9A-Z]/u,
    size: 44,
  },
};
const MASK = "dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd";

/** The check digit of the first 43 characters (R5). */
function checkDigitOf(s: string): string {
  return keyCheckDigit(s.slice(0, 43));
}

/**
 * Tells whether the value is an NF-e access key: 44 characters after normalisation, the layout of R4, and the check
 * digit of R5 right. Never throws because of the value; a non-string value gives `false`.
 */
export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && s.charAt(43) === checkDigitOf(s);
}

/**
 * Formats the 44 characters in groups of four, separated by spaces (R8). Throws {@link BrasilInterfaceError}
 * (`invalid_input`) for a value of the wrong shape. Does not check the check digit.
 */
export function format(value: string): string {
  return mask(MASK, canonicalOrThrow("nfeKey.format", value, SHAPE));
}

/**
 * Returns the 44-character canonical form (R9). Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of
 * the wrong shape. Does not check the check digit.
 */
export function parse(value: string): string {
  return canonicalOrThrow("nfeKey.parse", value, SHAPE);
}

/**
 * The fields of a valid NF-e access key. Throws for an invalid value (`invalid_input` for the shape,
 * `invalid_check_digit` for the check digit); never returns partial info.
 */
export function getInfo(value: string): NfeKeyInfo {
  const s = canonicalOrThrow("nfeKey.getInfo", value, SHAPE);
  if (s.charAt(43) !== checkDigitOf(s)) {
    throw new BrasilInterfaceError(
      "invalid_check_digit",
      "nfeKey.getInfo",
      "nfeKey.getInfo: check digit does not match",
      {
        rule: "nfeKey.R5",
      },
    );
  }
  return {
    uf: s.slice(0, 2),
    yearMonth: `20${s.slice(2, 4)}-${s.slice(4, 6)}`,
    issuer: s.slice(6, 20),
    model: s.slice(20, 22),
    series: s.slice(22, 25),
    number: s.slice(25, 34),
    emissionType: s.charAt(34),
    numericCode: s.slice(35, 43),
    checkDigit: s.charAt(43),
  };
}
