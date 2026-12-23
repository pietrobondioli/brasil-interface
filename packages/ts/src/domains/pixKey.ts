import { allSame, mod11, valueAt, weightedSum } from "../digits.js";
import { BrasilInterfaceError } from "../errors.js";
import { pixKeyAreaCodes } from "../generated/pixKeyAreaCodes.js";
import { bounded } from "../normalise.js";

/** What {@link getInfo} returns for a valid key: `phone`, `email`, `cpf`, `cnpj` or `random`. */
export interface PixKeyInfo {
  readonly type: string;
}

/** A key that passes its format has a type; a key that does not has the rule it fails. */
type Reading = { readonly type: string } | { readonly rule: string };

const FN = "pixKey.getInfo";
// R2: the DDD must be one of the 67 codes of the table (strict mode, DEC-65).
const DDDS = new Set(pixKeyAreaCodes.map(([ddd]) => ddd));
const PHONE = /^\+55[1-9]{2}9[0-9]{8}$/u;
// DEC-304: printable ASCII with no space; the "@" is checked by R9 on its own.
const EMAIL = /^[\x21-\x7E]+$/u;
const EMAIL_MAX = 77;
const CPF = /^[0-9]{11}$/u;
const CNPJ = /^[0-9A-Z]{14}$/u;
const RANDOM = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/u;
const CPF_DV1 = [10, 9, 8, 7, 6, 5, 4, 3, 2];
const CPF_DV2 = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2];
const CNPJ_DV1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
const CNPJ_DV2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

/** R4: 11 digits, not all the same, with the two check digits of `cpf` (R3 to R5). DEC-303. */
function cpfOk(s: string): boolean {
  return (
    CPF.test(s) &&
    !allSame(s) &&
    mod11(weightedSum(s.slice(0, 9), CPF_DV1)) === valueAt(s, 9) &&
    mod11(weightedSum(s.slice(0, 10), CPF_DV2)) === valueAt(s, 10)
  );
}

/** R5: 14 characters `0-9` and `A-Z`, with the two check digits of `cnpj` (R5, R6). DEC-303. */
function cnpjOk(s: string): boolean {
  return (
    CNPJ.test(s) &&
    mod11(weightedSum(s.slice(0, 12), CNPJ_DV1)) === valueAt(s, 12) &&
    mod11(weightedSum(s.slice(0, 13), CNPJ_DV2)) === valueAt(s, 13)
  );
}

/** The type of the value when it passes its format, or the rule it fails (R1 to R6, R9). */
function reading(value: unknown): Reading {
  const s = bounded(value);
  if (s === undefined) {
    return { rule: "pixKey.R1" };
  }
  if (s.startsWith("+")) {
    return PHONE.test(s) && DDDS.has(s.slice(3, 5)) ? { type: "phone" } : { rule: "pixKey.R2" };
  }
  if (s.includes("@")) {
    const parts = s.split("@");
    if (parts.length !== 2 || parts.some((part) => part === "")) {
      return { rule: "pixKey.R9" };
    }
    return EMAIL.test(s) && [...s].length <= EMAIL_MAX ? { type: "email" } : { rule: "pixKey.R3" };
  }
  const length = [...s].length;
  if (length === 11) {
    return cpfOk(s) ? { type: "cpf" } : { rule: "pixKey.R4" };
  }
  if (length === 14) {
    return cnpjOk(s) ? { type: "cnpj" } : { rule: "pixKey.R5" };
  }
  if (length === 36 && RANDOM.test(s)) {
    return { type: "random" };
  }
  return { rule: length === 36 ? "pixKey.R6" : "pixKey.R1" };
}

/**
 * Tells whether the value is a well-formed Pix key of one of the five types. Checks the format only, not the
 * DICT registration. Never throws because of the value.
 */
export function isValid(value: string): boolean {
  return "type" in reading(value);
}

/**
 * The type of a key that is valid by format. Throws {@link BrasilInterfaceError} (`invalid_input`) for any other
 * value, with the rule it fails.
 */
export function getInfo(value: string): PixKeyInfo {
  const r = reading(value);
  if ("rule" in r) {
    throw new BrasilInterfaceError("invalid_input", FN, `${FN}: the value is not a Pix key`, {
      rule: r.rule,
    });
  }
  return { type: r.type };
}
