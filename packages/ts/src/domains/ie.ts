import { DIGITS, mask, randomChars, valueAt, weightedSum } from "../digits.js";
import { BrasilInterfaceError } from "../errors.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { type Mode, flagOf, isAbsent, modeOf, rejectUndeclared } from "../options.js";
import { ufOf } from "../uf.js";

/** Options for {@link generate}. */
export interface GenerateOptions {
  /** The UF to draw for. Without it, a supported UF is drawn (SP today, C-SIG-9). */
  uf?: string;
  /** Return `ddd.ddd.ddd.ddd` instead of 12 digits. Default `false`. */
  formatted?: boolean;
}

/** Options for {@link isValid}. */
export interface IsValidOptions {
  /** `"permissive"` (default) or `"strict"`. Strict accepts a subset of what permissive accepts (C-MODE-2). */
  mode?: Mode;
}

// SP only (ie.R1, R2): 12 digits (commercial), or P and 12 digits (rural producer).
const SHAPE: Shape = { separators: ".-/ ", upper: true, pattern: /^P?[0-9]{12}$/u, rule: "ie.R2" };
const COMMERCIAL_LENGTH = 12;
const COMMERCIAL_MASK = "ddd.ddd.ddd.ddd";
const RURAL_MASK = "d-dddddddd.d/ddd";
const W1 = [1, 3, 4, 5, 6, 7, 8, 10];
const W2 = [3, 2, 10, 9, 8, 7, 6, 5, 4, 3, 2];

/** The UF is one whose rules are written: SP (R1). Runs before the value is read (C-SIG-1). */
function requireSupported(fn: string, uf: unknown): void {
  if (ufOf(fn, uf) !== "SP") {
    throw new BrasilInterfaceError("unsupported", fn, `${fn}: only SP has rules`, {
      rule: "ie.R1",
    });
  }
}

/** The last digit of the sum mod 11, so remainder 10 gives 0 (R3, R4, R5). */
function digit(chars: string, weights: readonly number[]): number {
  return (weightedSum(chars, weights) % 11) % 10;
}

function checkDigitsOk(s: string): boolean {
  if (s.length === COMMERCIAL_LENGTH) {
    return digit(s, W1) === valueAt(s, 8) && digit(s, W2) === valueAt(s, 11);
  }
  return digit(s.slice(1), W1) === valueAt(s, 9);
}

/** `mode` is checked but changes nothing: both SP forms are current (R8). */
/**
 * Tells whether the state registration is valid for the UF. Only SP is ruled for now.
 * A UF that is not one of the 27 raises `invalid_argument`; one of the other UFs raises `unsupported` (ie.R1).
 */
export function isValid(value: string, uf: string, options?: IsValidOptions): boolean {
  rejectUndeclared("ie.isValid", ["mode"], options);
  modeOf("ie.isValid", options?.mode);
  requireSupported("ie.isValid", uf);
  const s = canonical(value, SHAPE);
  return s !== undefined && checkDigitsOk(s);
}

/**
 * Formats an SP state registration with the display mask. Checks the shape only. Throws {@link BrasilInterfaceError} for a value of the wrong shape.
 */
export function format(value: string, uf: string): string {
  requireSupported("ie.format", uf);
  const s = canonicalOrThrow("ie.format", value, SHAPE);
  return mask(s.length === COMMERCIAL_LENGTH ? COMMERCIAL_MASK : RURAL_MASK, s);
}

/**
 * Generates a valid SP state registration, commercial form (R10). **Test data only**: it can belong to a real company.
 * Without `uf`, draws a supported UF (SP today). Checks the options first, then the UF: `invalid_argument` for a bad one, `unsupported` for a UF other than SP.
 */
export function generate(options?: GenerateOptions): string {
  rejectUndeclared("ie.generate", ["uf", "formatted"], options);
  const formatted = flagOf("ie.generate", "formatted", options?.formatted);
  if (!isAbsent(options?.uf)) {
    requireSupported("ie.generate", options?.uf);
  }
  const head = randomChars(8, DIGITS);
  const s = `${head}${digit(head, W1)}${randomChars(2, DIGITS)}`;
  const full = `${s}${digit(s, W2)}`;
  return formatted ? mask(COMMERCIAL_MASK, full) : full;
}

/**
 * Returns the canonical form of an SP state registration. Checks the shape only. Throws {@link BrasilInterfaceError} for a value of the wrong shape.
 */
export function parse(value: string, uf: string): string {
  requireSupported("ie.parse", uf);
  return canonicalOrThrow("ie.parse", value, SHAPE);
}
