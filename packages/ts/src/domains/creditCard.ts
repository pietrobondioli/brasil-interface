import { canonical, type Shape } from "../normalise.js";

// 12 to 19 ASCII digits (R1). Only the space separates (R2): any other character fails the pattern.
const SHAPE: Shape = {
  separators: " ",
  upper: false,
  pattern: /^[0-9]{12,19}$/u,
  rule: "creditCard.R1",
};

/** The Luhn sum S (R4): from the right, every second digit is doubled, minus 9 when above 9. */
function luhnSum(s: string): number {
  return [...s].reverse().reduce((sum, c, i) => {
    const d = Number(c);
    if (i % 2 === 0) {
      return sum + d;
    }
    const doubled = d * 2;
    return sum + (doubled > 9 ? doubled - 9 : doubled);
  }, 0);
}

/**
 * Tells whether the value is a card number that passes the Luhn check digit (R3). Only digits,
 * after the space separators go, and 12 to 19 of them. Never throws because of the value; a
 * non-string value gives `false`.
 */
export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && luhnSum(s) % 10 === 0;
}
