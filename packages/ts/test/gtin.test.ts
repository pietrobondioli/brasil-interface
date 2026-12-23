import { describe, expect, it } from "vitest";
import { gtin } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("gtin", () => {
  it("accepts GTIN-8, 12, 13 and 14 with the check digit right (R1 to R4)", () => {
    expect(gtin.isValid("73513537")).toBe(true);
    expect(gtin.isValid("036000291452")).toBe(true);
    expect(gtin.isValid("6291041500213")).toBe(true);
    expect(gtin.isValid("10614141000415")).toBe(true);
    expect(gtin.isValid("4006381333931")).toBe(true);
    expect(gtin.isValid("04006381333931")).toBe(true);
  });

  it("rejects a wrong check digit (R3, R4)", () => {
    expect(gtin.isValid("6291041500214")).toBe(false);
    expect(gtin.isValid("73513538")).toBe(false);
    expect(gtin.isValid("6291041500210")).toBe(false);
  });

  it("gives check digit 0 when the weighted sum is a multiple of 10, not 10 (R3)", () => {
    expect(gtin.isValid("50000050")).toBe(true);
    expect(gtin.isValid("00000000")).toBe(true);
    expect(gtin.isValid("50000058")).toBe(false);
    expect(gtin.getInfo("50000050").checkDigit).toBe("0");
  });

  it("accepts only lengths 8, 12, 13 and 14 (R1)", () => {
    expect(gtin.isValid("1234567")).toBe(false);
    expect(gtin.isValid("123456789")).toBe(false);
    expect(gtin.isValid("1234567890")).toBe(false);
    expect(gtin.isValid("36000291452")).toBe(false);
    expect(gtin.isValid("123456789012345")).toBe(false);
  });

  it("removes spaces, and rejects hyphens, dots and full-width digits (C-NORM-3, C-NORM-4)", () => {
    expect(gtin.isValid("4 006 381 333 931")).toBe(true);
    expect(gtin.isValid("  4006381333931\t")).toBe(true);
    expect(gtin.isValid("4006-381-333931")).toBe(false);
    expect(gtin.isValid("4006.381.333931")).toBe(false);
    expect(gtin.isValid("４００６３８１３３３９３１")).toBe(false);
  });

  it("rejects an empty string and a value over the 256 code point cap, and gives false for a non-string", () => {
    expect(gtin.isValid("")).toBe(false);
    expect(gtin.isValid("   ")).toBe(false);
    expect(gtin.isValid("0".repeat(257))).toBe(false);
    expect(gtin.isValid(4_006_381_333_931 as unknown as string)).toBe(false);
    expect(gtin.isValid(undefined as unknown as string)).toBe(false);
  });

  it("gets the GTIN type from the length, the canonical value and the check digit (R5)", () => {
    expect(gtin.getInfo("73513537")).toEqual({
      type: "GTIN-8",
      value: "73513537",
      checkDigit: "7",
    });
    expect(gtin.getInfo("036000291452")).toEqual({
      type: "GTIN-12",
      value: "036000291452",
      checkDigit: "2",
    });
    expect(gtin.getInfo("6291041500213")).toEqual({
      type: "GTIN-13",
      value: "6291041500213",
      checkDigit: "3",
    });
    expect(gtin.getInfo("04006381333931")).toEqual({
      type: "GTIN-14",
      value: "04006381333931",
      checkDigit: "1",
    });
    expect(gtin.getInfo("4 006 381 333 931")).toEqual({
      type: "GTIN-13",
      value: "4006381333931",
      checkDigit: "1",
    });
  });

  it("raises invalid_input for a wrong length (R1) and invalid_check_digit for a wrong digit (R3)", () => {
    expect(thrown(() => gtin.getInfo("1234567"))).toMatchObject({
      kind: "invalid_input",
      rule: "gtin.R1",
    });
    expect(thrown(() => gtin.getInfo(""))).toMatchObject({
      kind: "invalid_input",
      rule: "gtin.R1",
    });
    expect(thrown(() => gtin.getInfo("6291041500214"))).toMatchObject({
      kind: "invalid_check_digit",
      rule: "gtin.R3",
    });
  });
});
