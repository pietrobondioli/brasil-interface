import { describe, expect, it } from "vitest";
import { renavam } from "../src/index.js";

describe("renavam", () => {
  it("accepts 11 digits and pads a 9-digit historical code with 00", () => {
    expect(renavam.isValid("63977791104")).toBe(true);
    expect(renavam.isValid("63977791104 ")).toBe(true);
    expect(renavam.isValid("1234567890")).toBe(false);
  });

  it("generates values that pass isValid", () => {
    for (let i = 0; i < 50; i += 1) {
      expect(renavam.isValid(renavam.generate())).toBe(true);
    }
  });
});
