import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";

const SHAPE: Shape = {
  separators: " ",
  upper: false,
  pattern: /^[0-9]{15}$/u,
  rule: "cns.R1",
  steps: { symbol: "cns.R2", alphabet: "cns.R2", length: "cns.R1", chars: /[0-9]/u, size: 15 },
};

/** The weighted sum of the first `n` digits, weights 15 down to 1 at most (R4, R7). */
function weighted(s: string, n: number): number {
  let sum = 0;
  for (let p = 1; p <= n; p += 1) {
    sum += (s.charCodeAt(p - 1) - 48) * (16 - p);
  }
  return sum;
}

/** Definitive numbers (first digit 1 or 2): the check digit, or the R5 case with 001 and 8 (R4 to R6). */
function definitiveOk(s: string): boolean {
  const sum = weighted(s, 11);
  const r = sum % 11;
  if (r === 1) {
    return s.slice(11, 14) === "001" && s.charAt(14) === String(11 - ((sum + 2) % 11));
  }
  const dv = r === 0 ? 0 : 11 - r;
  return s.slice(11, 14) === "000" && s.charAt(14) === String(dv);
}

/** The check of R3 to R7: the first digit names the type, and each type has its own sum. */
function checksOk(s: string): boolean {
  if (s.startsWith("1") || s.startsWith("2")) {
    return definitiveOk(s);
  }
  if (s.startsWith("7") || s.startsWith("8") || s.startsWith("9")) {
    return weighted(s, 15) % 11 === 0;
  }
  return false;
}

/**
 * Tells whether the value has the shape and check digits of a CNS: 15 digits after normalisation, of a
 * definitive or a provisional number, with the check right. Never throws because of the value; a non-string
 * value gives `false`.
 */
export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && checksOk(s);
}

/** Returns the 15 canonical digits, with no mask (DEC-105). Throws `invalid_input` for a value of the wrong shape. */
export function format(value: string): string {
  return canonicalOrThrow("cns.format", value, SHAPE);
}

/** Returns the 15-digit canonical form. Throws `invalid_input` for a value of the wrong shape. Does not check the check digits. */
export function parse(value: string): string {
  return canonicalOrThrow("cns.parse", value, SHAPE);
}
