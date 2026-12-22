import { mask } from "../digits.js";
import { canonicalOrThrow, type Shape } from "../normalise.js";

// C-NORM-3: the dot and the space are removed. Seven ASCII digits remain (R1, R2, R3).
const SHAPE: Shape = {
  separators: ". ",
  upper: false,
  pattern: /^[0-9]{7}$/u,
  rule: "cest.R1",
  steps: {
    symbol: "cest.R3",
    alphabet: "cest.R1",
    length: "cest.R1",
    chars: /[0-9]/u,
    size: 7,
  },
};

/** Formats the 7 digits as `SS.III.SS` (R7). Does not check the segment list or the items in force (C-SIG-2). Throws {@link BrasilInterfaceError} (`invalid_input`). */
export function format(value: string): string {
  return mask("dd.ddd.dd", canonicalOrThrow("cest.format", value, SHAPE));
}

/** Returns the 7-digit canonical form (R8). Does not check the segment list or the items in force (C-SIG-2). Throws {@link BrasilInterfaceError} (`invalid_input`). */
export function parse(value: string): string {
  return canonicalOrThrow("cest.parse", value, SHAPE);
}
