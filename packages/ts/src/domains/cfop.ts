import { mask } from "../digits.js";
import { cfopCfop as rows } from "../generated/cfopCfop.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";

/** The record of a CFOP code, as {@link get} returns it (R4). */
export interface CfopInfo {
  /** The code in the `X.XXX` form. */
  readonly code: string;
  /** The wording in force (R5). */
  readonly description: string;
  /** `inbound` (first digit 1, 2 or 3) or `outbound` (5, 6 or 7). */
  readonly direction: string;
  /** `state`, `otherStates` or `abroad`, from the first digit (R4). */
  readonly destination: string;
}

// C-NORM-3: the dot and the space are removed. A letter or a symbol is never a digit (R2, R1).
const SHAPE: Shape = {
  separators: ". ",
  upper: false,
  pattern: /^[0-9]{4}$/u,
  rule: "cfop.R1",
  steps: {
    symbol: "cfop.R2",
    alphabet: "cfop.R1",
    length: "cfop.R1",
    chars: /[0-9]/u,
    size: 4,
  },
};

/** Whether the value is one of the 619 codes of the table, after R1 and R2 (R3). */
export function isValid(value: string): boolean {
  return get(value) !== null;
}

/** The record of a code, or `null` when the value is not one of the 619 codes (C-NULL-1). Never throws. */
export function get(value: string): CfopInfo | null {
  const s = canonical(value, SHAPE);
  if (s === undefined) {
    return null;
  }
  const row = rows.find(([code]) => code.replace(".", "") === s);
  return row === undefined
    ? null
    : { code: row[0], description: row[1], direction: row[2], destination: row[3] };
}

/** Formats the code as `X.XXX` (R6). Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape. */
export function format(value: string): string {
  return mask("d.ddd", canonicalOrThrow("cfop.format", value, SHAPE));
}

/** Returns the 4-digit canonical form (R7). Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape. */
export function parse(value: string): string {
  return canonicalOrThrow("cfop.parse", value, SHAPE);
}
