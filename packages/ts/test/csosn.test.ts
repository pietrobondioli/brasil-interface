import { describe, expect, it } from "vitest";
import { csosn } from "../src/index.js";

describe("csosn", () => {
  it("accepts the 10 codes of Annex III-A, with spaces at the ends or inside", () => {
    for (const v of ["101", "102", "103", "201", "202", "203", "300", "400", "500", "900"]) {
      expect(csosn.isValid(v)).toBe(true);
    }
    expect(csosn.isValid(" 101 ")).toBe(true);
    expect(csosn.isValid("1 0 1")).toBe(true);
  });

  it("rejects another code, a wrong length, a letter, another separator and an empty string", () => {
    for (const v of ["104", "000", "012", "1001", "0101", "1011", "10", "A01", "1.01", ""]) {
      expect(csosn.isValid(v)).toBe(false);
    }
  });

  it("gives false, not a throw, for a value that is not a string", () => {
    expect(csosn.isValid(null as unknown as string)).toBe(false);
  });
});
