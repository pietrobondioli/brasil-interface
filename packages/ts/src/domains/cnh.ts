import { BrasilInterfaceError } from "../errors.js";
import { allSame, DIGITS, randomChars, valueAt, weightedSum } from "../digits.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";

const SHAPE: Shape = { separators: " ", upper: false, pattern: /^[0-9]{11}$/ };
const W_DV1 = [9, 8, 7, 6, 5, 4, 3, 2, 1];
const W_DV2 = [1, 2, 3, 4, 5, 6, 7, 8, 9];

/** DV1, then DV2 from it (cnh.R4, R5). Returns [dv1, dv2] for the 9 base digits. */
function checkDigits(base: string): [number, number] {
  const r1 = weightedSum(base, W_DV1) % 11;
  const dv1 = r1 === 10 ? 0 : r1;
  const dsc = r1 === 10 ? 2 : 0;
  const x2 = ((weightedSum(base, W_DV2) % 11) - dsc + 11) % 11;
  return [dv1, x2 === 10 ? 0 : x2];
}

function checkDigitsOk(s: string): boolean {
  const [dv1, dv2] = checkDigits(s.slice(0, 9));
  return dv1 === valueAt(s, 9) && dv2 === valueAt(s, 10);
}

function valid(s: string): boolean {
  return !allSame(s) && checkDigitsOk(s);
}

export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && valid(s);
}

/** No sourced mask exists (DEC-43, cnh.R9). */
export function format(_value: string): string {
  throw new BrasilInterfaceError(
    "unsupported",
    "cnh.format",
    "cnh.format: no sourced mask (DEC-43)",
  );
}

export function parse(value: string): string {
  return canonicalOrThrow("cnh.parse", value, SHAPE);
}

export function generate(): string {
  for (;;) {
    const base = randomChars(9, DIGITS);
    const [dv1, dv2] = checkDigits(base);
    const s = `${base}${dv1}${dv2}`;
    if (valid(s)) return s;
  }
}
