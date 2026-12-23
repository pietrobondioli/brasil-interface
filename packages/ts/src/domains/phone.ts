import { DIGITS, randomChars, randomIndex } from "../digits.js";
import { BrasilInterfaceError } from "../errors.js";
import { phoneAreaCodes } from "../generated/data.js";
import { bounded, canonical, type Shape, trim } from "../normalise.js";
import { flagOf, rejectUndeclared } from "../options.js";

/** Options for {@link generate}. */
export interface GenerateOptions {
  /** Return `DD 9NNNN-NNNN` instead of 11 digits. Default `false`. */
  formatted?: boolean;
}

// Separators (C-NORM-3): parentheses, hyphen and space. `+` is never a separator (phone.R2).
const SHAPE: Shape = {
  separators: "()- ",
  upper: false,
  pattern: /^[0-9]{10,11}$/u,
  rule: "phone.R1",
};
const DDDS: readonly string[] = Object.keys(phoneAreaCodes);

/** Subscriber rule of the canonical form: 9 digits starting 7-9 (R4), or 8 digits starting 2-6 (R5). */
const MOBILE_START = /^[789]/u;
const FIXED_START = /^[2-6]/u;

/** CNG service numbers (R15): 10 digits, series 300, 303, 500, 800 or 900. */
const SERVICE = /^(?:300|303|500|800|900)[0-9]{7}$/u;

function subscriberOk(s: string): boolean {
  return s.length === 11 ? MOBILE_START.test(s.slice(2)) : FIXED_START.test(s.slice(2));
}

/** The canonical form, or `invalid_input` naming R2 for a `+` and R1 for any other shape error. */
function requireShape(fn: string, value: unknown): string {
  const s = canonical(value, SHAPE);
  if (s === undefined) {
    const t = bounded(value);
    const rule = t !== undefined && t.includes("+") ? "phone.R2" : "phone.R1";
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value has the wrong shape`, {
      rule,
    });
  }
  return s;
}

/** The canonical form of a value that passes R1, R2 and the subscriber rule (R4 or R5). Throws `invalid_input` otherwise. */
function shapeOrThrow(fn: string, value: unknown): string {
  const s = requireShape(fn, value);
  if (!subscriberOk(s)) {
    const rule = s.length === 11 ? "phone.R4" : "phone.R5";
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: subscriber shape is wrong`, {
      rule,
    });
  }
  return s;
}

/** The canonical form of a value that passes R1, R2, R3 (the DDD table) and the subscriber rule; undefined otherwise. */
function validDigits(value: unknown): string | undefined {
  const s = canonical(value, SHAPE);
  return s !== undefined && DDDS.includes(s.slice(0, 2)) && subscriberOk(s) ? s : undefined;
}

/** The display mask: `DD NNNN-NNNN` for a fixed number, `DD NNNNN-NNNN` for a mobile one (R10). */
function mask(s: string): string {
  const split = s.length === 10 ? 6 : 7;
  return `${s.slice(0, 2)} ${s.slice(2, split)}-${s.slice(split)}`;
}

/**
 * Tells whether the value is a valid phone number: a DDD from the table and a subscriber number
 * of the right shape (R1-R6, R8). Never throws because of the value; a non-string value gives `false`.
 */
export function isValid(value: string): boolean {
  return validDigits(value) !== undefined;
}

/** Tells whether the value is a valid fixed (landline) number: `isValid` with 10 digits (R13). */
export function isValidLandline(value: string): boolean {
  return validDigits(value)?.length === 10;
}

/** Tells whether the value is a valid mobile number: `isValid` with 11 digits (R14). */
export function isValidMobile(value: string): boolean {
  return validDigits(value)?.length === 11;
}

/**
 * Tells whether the value is a CNG service number: 10 digits after trim and separators, in series
 * 300, 303, 500, 800 or 900 (R15). No DDD check; 3-digit utility codes are not accepted (R16).
 */
export function isValidService(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && SERVICE.test(s);
}

/**
 * Formats as `DD NNNN-NNNN` (fixed) or `DD NNNNN-NNNN` (mobile). Checks the shape and the subscriber
 * rule only, not the DDD (R10). Throws {@link BrasilInterfaceError} (`invalid_input`) otherwise.
 */
export function format(value: string): string {
  return mask(shapeOrThrow("phone.format", value));
}

/**
 * Returns the canonical form (digits only, DDD and subscriber) of a value that passes the shape and
 * subscriber checks of `format`, without the DDD check (R11). Throws {@link BrasilInterfaceError}
 * (`invalid_input`) otherwise.
 */
export function parse(value: string): string {
  return shapeOrThrow("phone.parse", value);
}

/**
 * Removes a leading `+55` and the blanks after it (R9). Any other value comes back trimmed and unchanged.
 * Throws {@link BrasilInterfaceError} (`invalid_input`) for an empty value, or one with nothing after `+55`.
 */
export function removeInternationalDialingCode(value: string): string {
  const t = bounded(value);
  if (t === undefined || t === "") {
    throw new BrasilInterfaceError(
      "invalid_input",
      "phone.removeInternationalDialingCode",
      "phone.removeInternationalDialingCode: value is empty",
      {
        rule: "phone.R9",
      },
    );
  }
  if (!t.startsWith("+55")) {
    return t;
  }
  const rest = trim(t.slice(3));
  if (rest === "") {
    throw new BrasilInterfaceError(
      "invalid_input",
      "phone.removeInternationalDialingCode",
      "phone.removeInternationalDialingCode: nothing after +55",
      {
        rule: "phone.R9",
      },
    );
  }
  return rest;
}

/**
 * Generates a valid mobile phone number: a random DDD from the table and a subscriber starting with 9.
 * **Test data only**: a generated number can belong to a real person.
 */
export function generate(options?: GenerateOptions): string {
  rejectUndeclared("phone.generate", ["formatted"], options);
  const formatted = flagOf("phone.generate", "formatted", options?.formatted);
  const [ddd = ""] = DDDS.slice(randomIndex(DDDS.length), DDDS.length);
  const s = `${ddd}9${randomChars(8, DIGITS)}`;
  return formatted ? mask(s) : s;
}
