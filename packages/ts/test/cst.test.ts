import { describe, expect, it } from "vitest";
import { cst } from "../src/index.js";

describe("cst", () => {
  it("accepts an origin from 0 to 8 with a Table B code in force", () => {
    for (const v of [
      "000",
      "102",
      "590",
      "500",
      "051",
      "090",
      "040",
      "041",
      "015",
      "053",
      "061",
      "070",
    ]) {
      expect(cst.isValid(v)).toBe(true);
    }
    expect(cst.isValid(" 590 ")).toBe(true);
  });

  it("rejects the revoked codes 12, 13, 52, 72 and 74, a code outside Table B, an origin of 9, and a wrong shape", () => {
    for (const v of [
      "012",
      "013",
      "052",
      "072",
      "074",
      "101",
      "900",
      "930",
      "00",
      "0000",
      "A00",
      "0A0",
      "0.00",
      "",
    ]) {
      expect(cst.isValid(v)).toBe(false);
    }
  });

  it("gives false, not a throw, for a value that is not a string", () => {
    expect(cst.isValid(null as unknown as string)).toBe(false);
  });
});
