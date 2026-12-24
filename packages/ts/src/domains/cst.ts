import { canonical, type Shape } from "../normalise.js";

// R1 and R3 (origin, digit 0 to 8) and R4 (taxation, the 15 codes of Table B in force). Spaces are removed anywhere (R2, C-NORM-3).
const SHAPE: Shape = {
  separators: " ",
  upper: false,
  pattern: /^[0-8](?:00|02|10|15|20|30|40|41|50|51|53|60|61|70|90)$/u,
  rule: "cst.R5",
};

/**
 * Tells whether the value is an ICMS CST in force: an origin digit from Table A (0 to 8) followed by a Table B
 * code (R5). Never throws because of the value; a non-string value gives `false`.
 */
export function isValid(value: string): boolean {
  return canonical(value, SHAPE) !== undefined;
}
