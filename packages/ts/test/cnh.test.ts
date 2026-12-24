import { describe, expect, it } from "vitest";
import { cnh } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("cnh", () => {
  it("checks both digits with the DETRAN rule, including the dsc step", () => {
    expect(cnh.isValid("52361898337")).toBe(true);
    expect(cnh.isValid("52361898338")).toBe(false);
    expect(cnh.isValid("00000000000")).toBe(false);
  });

  it("refuses a wrong first check digit even when the second fits, and names R2 for letters", () => {
    expect(cnh.isValid("52361898347")).toBe(false);
    expect(thrown(() => cnh.parse("abcdefghijk"))).toMatchObject({ rule: "cnh.R2" });
  });

  it("generates valid numbers", () => {
    for (let i = 0; i < 50; i += 1) {
      expect(cnh.isValid(cnh.generate())).toBe(true);
    }
  });
});
