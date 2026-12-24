import { classTribClassTrib as rows } from "../generated/classTribClassTrib.js";
import { canonical, type Shape } from "../normalise.js";

/** The record of a cClassTrib code, as {@link get} returns it (R3). */
export interface ClassTribInfo {
  /** The six-digit code. */
  readonly code: string;
  /** The description as printed on the SVRS page. */
  readonly description: string;
  /** The CST code: the first three digits (R1). */
  readonly cst: string;
  /** The first day the row is in force, as the page gives it (YYYY-MM-DD). */
  readonly validFrom: string;
  /** The last day the row is in force, or null while it is in force (C-SIG-11, DEC-245). */
  readonly validUntil: string | null;
}

// C-NORM-3: the ASCII space is the only separator. A dot, a hyphen or any other character is invalid (R1).
const SHAPE: Shape = {
  separators: " ",
  upper: false,
  pattern: /^[0-9]{6}$/u,
  rule: "classTrib.R1",
};

/** Whether the value is one of the 173 codes of the table, after R1 (R2). */
export function isValid(value: string): boolean {
  return get(value) !== null;
}

/** The record of a code, or `null` when the value is not one of the 173 codes (C-NULL-1). Never throws. */
export function get(value: string): ClassTribInfo | null {
  const s = canonical(value, SHAPE);
  if (s === undefined) {
    return null;
  }
  const row = rows.find(([code]) => code === s);
  return row === undefined
    ? null
    : { code: row[0], description: row[1], cst: row[2], validFrom: row[3], validUntil: row[4] };
}
