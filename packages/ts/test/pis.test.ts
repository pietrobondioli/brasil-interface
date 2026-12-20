import { describe, expect, it } from "vitest";
import { pis } from "../src/index.js";

const MASKED = /^\d{3}\.\d{5}\.\d{2}-\d$/u;

describe("pis", () => {
  it("accepts a valid number and rejects 00000000000", () => {
    expect(pis.isValid("120.12345.67-2")).toBe(true);
    expect(pis.isValid("12012345672")).toBe(true);
    expect(pis.isValid("00000000000")).toBe(false);
  });

  it("formats with the PIS mask", () => {
    expect(pis.format("12012345672")).toBe("120.12345.67-2");
  });

  it("generates values that pass isValid, never 00000000000", () => {
    for (let i = 0; i < 50; i += 1) {
      expect(pis.isValid(pis.generate())).toBe(true);
    }
    expect(pis.generate({ formatted: true })).toMatch(MASKED);
  });
});
