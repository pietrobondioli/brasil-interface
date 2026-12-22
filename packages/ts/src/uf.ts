import { badArgument } from "./errors.js";
import { trim } from "./normalise.js";

const UFS = new Set(
  "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split(" "),
);
// Checked before folding: toUpperCase would turn U+017F into S.
const TWO_LETTERS = /^[A-Za-z]{2}$/u;

/** The canonical UF of an argument or option, or `invalid_argument` naming `rule` (C-NORM-9 by default). */
export function ufOf(fn: string, value: unknown, rule = "C-NORM-9"): string {
  const code = typeof value === "string" ? trim(value) : "";
  const uf = code.toUpperCase();
  if (!(TWO_LETTERS.test(code) && UFS.has(uf))) {
    throw badArgument(fn, "uf", rule, "uf is not one of the 27 codes");
  }
  return uf;
}
