import { BrasilInterfaceError } from "../errors.js";
import { DIGITS, randomChars, randomIndex, valueAt, weightedSum } from "../digits.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { type Mode, modeOf } from "../options.js";

export interface IsValidOptions {
  mode?: Mode;
}

export interface VoterIdInfo {
  uf: string;
}

const SHAPE: Shape = { separators: " ", upper: false, pattern: /^[0-9]{12}$/ };
const W1 = [2, 3, 4, 5, 6, 7, 8, 9];
const W2 = [7, 8, 9];

// UF codes 01-28 in order (voterId.R3). Code 28 is abroad.
const UFS = [
  "SP",
  "MG",
  "RJ",
  "RS",
  "BA",
  "PR",
  "CE",
  "PE",
  "SC",
  "GO",
  "MA",
  "PB",
  "PA",
  "ES",
  "PI",
  "RN",
  "AL",
  "MT",
  "MS",
  "DF",
  "SE",
  "AM",
  "RO",
  "AC",
  "AP",
  "RR",
  "TO",
  "Exterior",
];

/** The UF code at positions 9-10, as a number (01-99). */
function ufCode(s: string): number {
  return Number(s.slice(8, 10));
}

/** UF code is 01-28 (R4). parse does not check it (R12). */
function ufOk(s: string): boolean {
  const code = ufCode(s);
  return code >= 1 && code <= UFS.length;
}

/**
 * Digits accepted for remainder `sum mod 11` (R7). Remainder 10 gives 0. Remainder 0 gives 0 or 1
 * for SP and MG (strict: 1 only). Other remainders give themselves.
 */
function acceptedDigits(sum: number, uf: number, mode: Mode): number[] {
  const r = sum % 11;
  if (r === 10) return [0];
  if (r === 0 && (uf === 1 || uf === 2)) return mode === "strict" ? [1] : [0, 1];
  return [r];
}

/** DV1 (position 11) and DV2 (position 12) match in `mode` (R5, R6). DV2 uses DV1 as written. */
function checkDigitsOk(s: string, mode: Mode): boolean {
  const uf = ufCode(s);
  const dv1 = valueAt(s, 10);
  const sum1 = weightedSum(s.slice(0, 8), W1);
  const sum2 = weightedSum(s.slice(8, 11), W2);
  return (
    acceptedDigits(sum1, uf, mode).includes(dv1) &&
    acceptedDigits(sum2, uf, mode).includes(valueAt(s, 11))
  );
}

/** A strict-mode voter ID with a random UF in 01-28. */
function build(): string {
  const uf = 1 + randomIndex(UFS.length);
  const head = `${randomChars(8, DIGITS)}${String(uf).padStart(2, "0")}`;
  const dv1 = acceptedDigits(weightedSum(head.slice(0, 8), W1), uf, "strict")[0] ?? 0;
  const dv2 = acceptedDigits(weightedSum(`${head.slice(8)}${dv1}`, W2), uf, "strict")[0] ?? 0;
  return `${head}${dv1}${dv2}`;
}

export function isValid(value: string, options?: IsValidOptions): boolean {
  const mode = modeOf("voterId.isValid", options?.mode);
  const s = canonical(value, SHAPE);
  return s !== undefined && ufOk(s) && checkDigitsOk(s, mode);
}

/** No sourced mask exists (DEC-43, voterId.R13). */
export function format(_value: string): string {
  throw new BrasilInterfaceError(
    "unsupported",
    "voterId.format",
    "voterId.format: no sourced mask (DEC-43)",
  );
}

export function parse(value: string): string {
  return canonicalOrThrow("voterId.parse", value, SHAPE);
}

export function generate(): string {
  return build();
}

export function getInfo(value: string): VoterIdInfo {
  const s = canonicalOrThrow("voterId.getInfo", value, SHAPE);
  if (!ufOk(s)) {
    throw new BrasilInterfaceError(
      "invalid_input",
      "voterId.getInfo",
      "voterId.getInfo: UF code outside 01-28",
    );
  }
  if (!checkDigitsOk(s, "permissive")) {
    throw new BrasilInterfaceError(
      "invalid_check_digit",
      "voterId.getInfo",
      "voterId.getInfo: check digits do not match",
    );
  }
  return { uf: UFS[ufCode(s) - 1] ?? "" };
}
