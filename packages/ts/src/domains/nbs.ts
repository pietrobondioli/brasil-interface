import { mask } from "../digits.js";
import { nbsCodes as rows } from "../generated/nbsCodes.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";

/** The record of an NBS code, as {@link get} returns it (R3). */
export interface NbsInfo {
  /** The nine-digit code. */
  readonly code: string;
  /** The title printed on the code's row. */
  readonly title: string;
}

// C-NORM-3: the dot and the space are removed. Nine digits, the first of them 1 (R1, R4).
const SHAPE: Shape = { separators: ". ", upper: false, pattern: /^1[0-9]{8}$/u, rule: "nbs.R1" };

/** Whether the value is one of the 915 codes of the table (R2). */
export function isValid(value: string): boolean {
  return get(value) !== null;
}

/** The record of a code, or `null` when the value is not one of the 915 codes (C-NULL-1). Never throws. */
export function get(value: string): NbsInfo | null {
  const s = canonical(value, SHAPE);
  if (s === undefined) {
    return null;
  }
  const row = rows.find(([code]) => code === s);
  return row === undefined ? null : { code: row[0], title: row[1] };
}

/** Formats the code as `N.NNNN.NN.NN` (R4). Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape. */
export function format(value: string): string {
  return mask("d.dddd.dd.dd", canonicalOrThrow("nbs.format", value, SHAPE));
}

/** Returns the nine-digit canonical form (R4). Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape. */
export function parse(value: string): string {
  return canonicalOrThrow("nbs.parse", value, SHAPE);
}
