import { describe, expect, it } from "vitest";
import { cnh } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("cnh", () => {
  it("checks both digits with the DETRAN rule, including the dsc step", () => {
    expect(cnh.isValid("62472927637")).toBe(true);
    expect(cnh.isValid("62472927638")).toBe(false);
    expect(cnh.isValid("00000000000")).toBe(false);
  });

  it("generates valid numbers", () => {
    for (let i = 0; i < 50; i++) expect(cnh.isValid(cnh.generate())).toBe(true);
  });

  it("has no mask, so format is unsupported", () => {
    expect(thrown(() => cnh.format("62472927637"))).toMatchObject({
      kind: "unsupported",
      function: "cnh.format",
    });
  });
});
