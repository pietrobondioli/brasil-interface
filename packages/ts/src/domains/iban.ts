import { mask } from "../digits.js";
import { BrasilInterfaceError } from "../errors.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";

/** The parts of a Brazilian IBAN, as {@link getInfo} returns them. */
export interface IbanInfo {
  /** The ISPB of the bank (positions 5 to 12). */
  readonly ispb: string;
  /** The branch (positions 13 to 17). */
  readonly branch: string;
  /** The account, with its own check digit (positions 18 to 27). */
  readonly account: string;
  /** The account type (position 28). */
  readonly accountType: string;
  /** The holder (position 29). */
  readonly holder: string;
}

const LENGTH = 29;
// Each longer prefix of the value, and the rule of the part that breaks it (R2 to R8, in order). A value of the
// right length that passes them all breaks the last two characters (R9).
const PREFIXES: readonly (readonly [RegExp, string])[] = [
  [/^BR/u, "iban.R2"],
  [/^BR[0-9]{2}/u, "iban.R3"],
  [/^BR[0-9]{10}/u, "iban.R5"],
  [/^BR[0-9]{15}/u, "iban.R6"],
  [/^BR[0-9]{25}/u, "iban.R7"],
  [/^BR[0-9]{25}[0-9A-Z]/u, "iban.R8"],
];

/** The length (R1), then the first part the value breaks (R2 to R9). */
function brokenRule(s: string | undefined): string {
  if (s === undefined || [...s].length !== LENGTH) {
    return "iban.R1";
  }
  return PREFIXES.find(([prefix]) => !prefix.test(s))?.[1] ?? "iban.R9";
}

const SHAPE: Shape = {
  separators: " ",
  upper: true,
  pattern: /^BR[0-9]{25}[0-9A-Z]{2}$/u,
  rule: "iban.R1",
  broken: brokenRule,
};
const MASK = "dddd dddd dddd dddd dddd dddd dddd d";

/** The check digits as a number: positions 3 and 4 must be 02 to 98 (R3). */
function checkPair(s: string): number {
  return Number(s.slice(2, 4));
}

/** The number mod 97 of the canonical form moved to the end, with each letter as A=10 to Z=35 (R4). */
function mod97(s: string): number {
  const digits = [...`${s.slice(4)}BR${s.slice(2, 4)}`].map((c) =>
    c >= "A" ? String(c.charCodeAt(0) - 55) : c,
  );
  let r = 0;
  for (const d of digits.join("")) {
    r = (r * 10 + Number(d)) % 97;
  }
  return r;
}

/** Tells whether the check digits are right (R3 and R4). */
function checkOk(s: string): boolean {
  const pair = checkPair(s);
  return pair >= 2 && pair <= 98 && mod97(s) === 1;
}

/**
 * Tells whether the value has the shape and check digits of a Brazilian IBAN: 29 characters after
 * normalisation, starting with BR, with the check digits right. Never throws because of the value.
 */
export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && checkOk(s);
}

/** Formats in groups of four characters separated by a space. Does not check the check digits. Throws `invalid_input`. */
export function format(value: string): string {
  return mask(MASK, canonicalOrThrow("iban.format", value, SHAPE));
}

/** Returns the 29-character canonical form. Does not check the check digits. Throws `invalid_input`. */
export function parse(value: string): string {
  return canonicalOrThrow("iban.parse", value, SHAPE);
}

/**
 * The ISPB, branch, account, account type and holder of a valid IBAN. Throws `invalid_input` for a wrong
 * shape, and `invalid_check_digit` for a wrong check pair (R3 when out of range, R4 otherwise).
 */
export function getInfo(value: string): IbanInfo {
  const s = canonicalOrThrow("iban.getInfo", value, SHAPE);
  if (!checkOk(s)) {
    const rule = checkPair(s) < 2 || checkPair(s) > 98 ? "iban.R3" : "iban.R4";
    throw new BrasilInterfaceError(
      "invalid_check_digit",
      "iban.getInfo",
      "iban.getInfo: wrong check digits",
      {
        rule,
      },
    );
  }
  return {
    ispb: s.slice(4, 12),
    branch: s.slice(12, 17),
    account: s.slice(17, 27),
    accountType: s.slice(27, 28),
    holder: s.slice(28),
  };
}
