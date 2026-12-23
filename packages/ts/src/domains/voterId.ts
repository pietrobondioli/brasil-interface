import { DIGITS, randomChars, randomIndex, valueAt, weightedSum } from "../digits.js";
import { BrasilInterfaceError } from "../errors.js";
import { voterIdUfCodes } from "../generated/data.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { type Mode, modeOf, rejectUndeclared } from "../options.js";

/** Options for {@link isValid}. */
export interface IsValidOptions {
  /** `"permissive"` (default) or `"strict"`. Strict accepts a subset of what permissive accepts (voterId.R8). */
  mode?: Mode;
}

/** What {@link getInfo} returns for a valid voter ID. */
export interface VoterIdInfo {
  /** The UF of issue. */
  uf: string;
}

const SHAPE: Shape = {
  separators: " ",
  upper: false,
  pattern: /^[0-9]{12}$/u,
  rule: "voterId.R1",
  steps: { symbol: "voterId.R2", alphabet: "voterId.R2", length: "voterId.R1", chars: /[0-9]/u },
};
const W1 = [2, 3, 4, 5, 6, 7, 8, 9];
const W2 = [7, 8, 9];

// UF codes 01-28 (voterId.R3). Code 28 is abroad.
const UF_COUNT = 28;

/** The UF code at positions 9-10, as a number (01-99). */
function ufCode(s: string): number {
  return Number(s.slice(8, 10));
}

/** UF code is 01-28 (R4). parse does not check it (R12). */
function ufOk(s: string): boolean {
  const code = ufCode(s);
  return code >= 1 && code <= UF_COUNT;
}

/**
 * Digits accepted for remainder `sum mod 11` (R7). Remainder 10 gives 0. Remainder 0 gives 0 or 1
 * for SP and MG (strict: 1 only). Other remainders give themselves.
 */
function acceptedDigits(sum: number, uf: number, mode: Mode): number[] {
  if (mode === "permissive" && sum % 11 === 0 && (uf === 1 || uf === 2)) {
    return [0, 1];
  }
  return [strictDigit(sum, uf)];
}

/** The one digit strict mode accepts for `sum` (R7). */
function strictDigit(sum: number, uf: number): number {
  const r = sum % 11;
  if (r === 10) {
    return 0;
  }
  return r === 0 && (uf === 1 || uf === 2) ? 1 : r;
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

/** The first check digit that is wrong in permissive mode: DV1 (R5), else DV2 (R6). */
function digitRule(s: string): string {
  const dv1 = acceptedDigits(weightedSum(s.slice(0, 8), W1), ufCode(s), "permissive").includes(
    valueAt(s, 10),
  );
  return dv1 ? "voterId.R6" : "voterId.R5";
}

/** A strict-mode voter ID with a random UF in 01-28. */
function build(): string {
  const uf = 1 + randomIndex(UF_COUNT);
  const head = `${randomChars(8, DIGITS)}${String(uf).padStart(2, "0")}`;
  const dv1 = strictDigit(weightedSum(head.slice(0, 8), W1), uf);
  const dv2 = strictDigit(weightedSum(`${head.slice(8)}${dv1}`, W2), uf);
  return `${head}${dv1}${dv2}`;
}

/**
 * Tells whether the value is a valid voter ID (título de eleitor): 12 digits with both check digits right for the chosen mode.
 * Never throws because of the value.
 */
export function isValid(value: string, options?: IsValidOptions): boolean {
  rejectUndeclared("voterId.isValid", ["mode"], options);
  const mode = modeOf("voterId.isValid", options?.mode);
  const s = canonical(value, SHAPE);
  return s !== undefined && ufOk(s) && checkDigitsOk(s, mode);
}

/**
 * Returns the canonical form: 12 digits. Checks the shape only, not the check digits.
 * Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape.
 */
export function parse(value: string): string {
  return canonicalOrThrow("voterId.parse", value, SHAPE);
}

/**
 * Generates a voter ID valid in strict mode. **Test data only**: a generated voter ID can belong to a real person.
 */
export function generate(): string {
  return build();
}

/**
 * UF of issue (R10). The value must be valid in permissive mode (R11): a bad shape or an unknown
 * UF code is invalid_input, wrong check digits are invalid_check_digit.
 */
/**
 * The UF of issue of a valid voter ID. Throws for an invalid value; never returns partial info.
 */
export function getInfo(value: string): VoterIdInfo {
  const s = canonicalOrThrow("voterId.getInfo", value, SHAPE);
  const codes: Readonly<Record<string, string>> = voterIdUfCodes;
  const uf = codes[s.slice(8, 10)];
  if (uf === undefined) {
    throw new BrasilInterfaceError(
      "invalid_input",
      "voterId.getInfo",
      "voterId.getInfo: UF code is not 01-28",
      { rule: "voterId.R4" },
    );
  }
  if (!checkDigitsOk(s, "permissive")) {
    throw new BrasilInterfaceError(
      "invalid_check_digit",
      "voterId.getInfo",
      "voterId.getInfo: check digits do not match",
      { rule: digitRule(s) },
    );
  }
  return { uf };
}
