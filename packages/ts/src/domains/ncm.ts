import { ncmNcm as rows } from "../generated/ncmNcm.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { mask } from "../digits.js";

// C-NORM-3: the dot and the space are removed, at any position. A letter or a symbol is invalid (R1).
const SHAPE: Shape = { separators: ". ", upper: false, pattern: /^[0-9]{8}$/u, rule: "ncm.R1" };

const ITEMS: ReadonlySet<string> = new Set(rows.map(([code]) => code));

/** Whether the value is one of the 10,516 items of the Siscomex file, after R1 (R2). */
export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && ITEMS.has(mask("dddd.dd.dd", s));
}

/** Formats the item as `NNNN.NN.NN` (R3). Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape. */
export function format(value: string): string {
  return mask("dddd.dd.dd", canonicalOrThrow("ncm.format", value, SHAPE));
}

/** Returns the eight digits (R3). Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape. */
export function parse(value: string): string {
  return canonicalOrThrow("ncm.parse", value, SHAPE);
}
