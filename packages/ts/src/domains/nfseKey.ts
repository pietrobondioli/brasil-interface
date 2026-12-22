import { keyCheckDigit } from "../digits.js";
import { BrasilInterfaceError } from "../errors.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";

/** What {@link getInfo} returns for a valid NFS-e access key (R9, R10). */
export interface NfseKeyInfo {
  /** Positions 1-7: the IBGE municipality code (cMun). */
  municipalityCode: string;
  /** Position 8: the environment (ambGer). */
  environment: string;
  /** Position 9: `1` for a CPF issuer, `2` for a CNPJ issuer (R5). */
  federalIdKind: string;
  /** Positions 10-23: the issuer, a CPF completed with `000` on the left, or a CNPJ (alphanumeric from July 2026). */
  federalId: string;
  /** Positions 24-36: the NFS-e number (nNFSe). */
  number: string;
  /** Positions 37-40 (AAMM) as `YYYY-MM`, with the year read as `20AA`. */
  yearMonth: string;
  /** Positions 41-45: the series of the DPS. */
  series: string;
  /** Positions 46-49: the random code, letters allowed (R6). */
  randomCode: string;
  /** Position 50: the check digit (R8). */
  checkDigit: string;
}

// Positions 10-21 and 41-49 may be letters (R5, R6, R7). Position 9 and the other digit fields are checked in federalIdOk.
const SHAPE: Shape = {
  separators: " ",
  upper: true,
  pattern: /^[0-9]{9}[A-Z0-9]{12}[0-9]{19}[A-Z0-9]{9}[0-9]$/u,
  rule: "nfseKey.R4",
  steps: {
    symbol: "nfseKey.R2",
    alphabet: "nfseKey.R4",
    length: "nfseKey.R1",
    chars: /[0-9A-Z]/u,
    size: 50,
  },
};
const CPF_DIGITS = /^[0-9]{11}$/u;

/**
 * R5: position 9 is `1` (CPF) or `2` (CNPJ). A CPF has `000` at 10-12 and digits at 13-23; a CNPJ's letters and digits
 * at 10-23 are already allowed by the shape.
 */
function federalIdOk(s: string): boolean {
  switch (s.charAt(8)) {
    case "1":
      return s.slice(9, 12) === "000" && CPF_DIGITS.test(s.slice(12, 23));
    case "2":
      return true;
    default:
      return false;
  }
}

/** The check digit of the first 49 characters (R8). */
function checkDigitOf(s: string): string {
  return keyCheckDigit(s.slice(0, 49));
}

/** Shape (R1 to R4) and the federal identifier (R5), or throws `invalid_input` naming the rule that fails. */
function shapeOrThrow(fn: string, value: unknown): string {
  const s = canonicalOrThrow(fn, value, SHAPE);
  if (!federalIdOk(s)) {
    throw new BrasilInterfaceError(
      "invalid_input",
      fn,
      `${fn}: the federal identifier has the wrong shape`,
      {
        rule: "nfseKey.R5",
      },
    );
  }
  return s;
}

/**
 * Tells whether the value is an NFS-e access key: 50 characters after normalisation, the layout and federal
 * identifier rules, and the check digit (R8) right. Never throws because of the value; a non-string value gives `false`.
 */
export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && federalIdOk(s) && s.charAt(49) === checkDigitOf(s);
}

/**
 * Returns the 50-character canonical form (R11). Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of
 * the wrong shape. Does not check the check digit.
 */
export function parse(value: string): string {
  return shapeOrThrow("nfseKey.parse", value);
}

/**
 * The fields of a valid NFS-e access key. Throws for an invalid value (`invalid_input` for the shape,
 * `invalid_check_digit` for the check digit); never returns partial info.
 */
export function getInfo(value: string): NfseKeyInfo {
  const s = shapeOrThrow("nfseKey.getInfo", value);
  if (s.charAt(49) !== checkDigitOf(s)) {
    throw new BrasilInterfaceError(
      "invalid_check_digit",
      "nfseKey.getInfo",
      "nfseKey.getInfo: check digit does not match",
      {
        rule: "nfseKey.R8",
      },
    );
  }
  return {
    municipalityCode: s.slice(0, 7),
    environment: s.charAt(7),
    federalIdKind: s.charAt(8),
    federalId: s.slice(9, 23),
    number: s.slice(23, 36),
    yearMonth: `20${s.slice(36, 38)}-${s.slice(38, 40)}`,
    series: s.slice(40, 45),
    randomCode: s.slice(45, 49),
    checkDigit: s.charAt(49),
  };
}
