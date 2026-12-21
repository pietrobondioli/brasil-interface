import { describe, expect, it } from "vitest";
import { cnh } from "../src/index.js";

describe("cnh", () => {
  it("checks both digits with the DETRAN rule, including the dsc step", () => {
    expect(cnh.isValid("62472927637")).toBe(true);
    expect(cnh.isValid("62472927638")).toBe(false);
    expect(cnh.isValid("00000000000")).toBe(false);
  });

  it("generates valid numbers", () => {
    for (let i = 0; i < 50; i += 1) {
      expect(cnh.isValid(cnh.generate())).toBe(true);
    }
  });
});
