import { canonical, type Shape } from "../normalise.js";

// The 10 codes of Annex III-A (R3). Spaces are removed anywhere (R2, C-NORM-3). The CRT is not checked (R4, a use rule).
const SHAPE: Shape = {
  separators: " ",
  upper: false,
  pattern: /^(?:101|102|103|201|202|203|300|400|500|900)$/u,
  rule: "csosn.R3",
};

/** Tells whether the value is one of the 10 CSOSN codes of Annex III-A (R5). Never throws because of the value. */
export function isValid(value: string): boolean {
  return canonical(value, SHAPE) !== undefined;
}
