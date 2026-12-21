import { mask, valueAt, weightedSum } from "../digits.js";
import { BrasilInterfaceError } from "../errors.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { type Mode, modeOf, rejectExtra, rejectUndeclared } from "../options.js";
import { ufOf } from "../uf.js";

export interface IsValidOptions {
  mode?: Mode;
}

// SP only (ie.R1, R2): 12 digits (commercial), or P and 12 digits (rural producer).
const SHAPE: Shape = { separators: ".-/ ", upper: true, pattern: /^P?[0-9]{12}$/u };
const COMMERCIAL_LENGTH = 12;
const COMMERCIAL_MASK = "ddd.ddd.ddd.ddd";
const RURAL_MASK = "d-dddddddd.d/ddd";
const W1 = [1, 3, 4, 5, 6, 7, 8, 10];
const W2 = [3, 2, 10, 9, 8, 7, 6, 5, 4, 3, 2];

/** The UF is one whose rules are written: SP (R1). Runs before the value is read (C-SIG-1). */
function requireSupported(fn: string, uf: unknown): void {
  if (ufOf(fn, uf) !== "SP") {
    throw new BrasilInterfaceError("unsupported", fn, `${fn}: only SP has rules`);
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
export function isValid(value: string, uf: string, options?: IsValidOptions): boolean {
  rejectUndeclared("ie.isValid", ["mode"], options);
  modeOf("ie.isValid", options?.mode);
  requireSupported("ie.isValid", uf);
  const s = canonical(value, SHAPE);
  return s !== undefined && checkDigitsOk(s);
}

export function format(value: string, uf: string): string;
export function format(value: string, uf: string, extra?: unknown): string {
  rejectExtra("ie.format", extra);
  requireSupported("ie.format", uf);
  const s = canonicalOrThrow("ie.format", value, SHAPE);
  return mask(s.length === COMMERCIAL_LENGTH ? COMMERCIAL_MASK : RURAL_MASK, s);
}

export function parse(value: string, uf: string): string;
export function parse(value: string, uf: string, extra?: unknown): string {
  rejectExtra("ie.parse", extra);
  requireSupported("ie.parse", uf);
  return canonicalOrThrow("ie.parse", value, SHAPE);
}
