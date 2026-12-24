import { describe, expect, it } from "vitest";
import { cns } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("cns", () => {
  it("accepts definitive numbers with the check digit right (R4 to R6)", () => {
    expect(cns.isValid("123456789010000")).toBe(true);
    expect(cns.isValid("200055910360003")).toBe(true);
    expect(cns.isValid("111111111110000")).toBe(true);
  });

  it("accepts the R5 case, where the remainder is 1 and the number ends in 001 and 8", () => {
    expect(cns.isValid("100000000060018")).toBe(true);
    expect(cns.isValid("100000000060010")).toBe(false);
  });

  it("accepts provisional numbers whose weighted sum is a multiple of 11 (R7)", () => {
    expect(cns.isValid("700000000000005")).toBe(true);
    expect(cns.isValid("898001161218361")).toBe(true);
    expect(cns.isValid("900012345678906")).toBe(true);
    expect(cns.isValid("700000000000006")).toBe(false);
  });

  it("rejects a wrong check digit on a definitive number", () => {
    expect(cns.isValid("123456789010001")).toBe(false);
    expect(cns.isValid("111111111111111")).toBe(false);
  });

  it("rejects a first digit with no type (DEC-104)", () => {
    expect(cns.isValid("000000000000000")).toBe(false);
    expect(cns.isValid("300000000000000")).toBe(false);
  });

  it("removes spaces and trims, and rejects other separators and characters", () => {
    expect(cns.isValid("123 456 789 010 000")).toBe(true);
    expect(cns.isValid("  123456789010000\t")).toBe(true);
    expect(cns.isValid("123.456.789-010000")).toBe(false);
    expect(cns.isValid("１２３４５６７８９０１００００")).toBe(false);
  });

  it("rejects a wrong length, an empty string, and a value over the 256 code point cap", () => {
    expect(cns.isValid("12345678901000")).toBe(false);
    expect(cns.isValid("1234567890100000")).toBe(false);
    expect(cns.isValid("")).toBe(false);
    expect(cns.isValid("1".repeat(257))).toBe(false);
  });

  it("gives false, not a throw, for a value that is not a string", () => {
    expect(cns.isValid(123_456_789_010_000 as unknown as string)).toBe(false);
    expect(cns.isValid(undefined as unknown as string)).toBe(false);
  });

  it("formats and parses to the 15 canonical digits, with no mask and no check", () => {
    expect(cns.format("123 456 789 010 000")).toBe("123456789010000");
    expect(cns.format("123456789010001")).toBe("123456789010001");
    expect(cns.parse("  100000000060010  ")).toBe("100000000060010");
    expect(cns.parse("700000000000006")).toBe("700000000000006");
  });

  it("names the rule a wrong shape breaks: length R1, any other character R2", () => {
    expect(thrown(() => cns.format("12345"))).toMatchObject({
      kind: "invalid_input",
      rule: "cns.R1",
    });
    expect(thrown(() => cns.parse(""))).toMatchObject({ kind: "invalid_input", rule: "cns.R1" });
    expect(thrown(() => cns.format("123.456.789-010000"))).toMatchObject({
      kind: "invalid_input",
      rule: "cns.R2",
    });
    expect(thrown(() => cns.parse("１２３４５６７８９０１００００"))).toMatchObject({
      kind: "invalid_input",
      rule: "cns.R2",
    });
  });

  it("gives invalid_input for a value that is not a string", () => {
    expect(thrown(() => cns.format(123_456_789_010_000 as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "cns.R1",
    });
  });
});

describe("cns, the 001 and 000 blocks (R5, R6)", () => {
  it("refuses the 000 block when the remainder is 1, which needs 001 and 8 (R5)", () => {
    // pis11 10000000006 gives s = 45, r = 1: positions 12 to 14 must be 001.
    expect(cns.isValid("100000000060008")).toBe(false);
  });

  it("refuses the 001 block when the remainder is not 1, which needs 000 (R6)", () => {
    // pis11 10000000000 gives s = 15, r = 4, dv = 7: positions 12 to 14 must be 000.
    expect(cns.isValid("100000000000017")).toBe(false);
  });
});
