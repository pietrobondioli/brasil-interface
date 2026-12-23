import { describe, expect, it } from "vitest";
import { legalNature } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("legalNature: validity and records", () => {
  it("accepts the codes of the table with the hyphen, without it, and with spaces anywhere", () => {
    expect(legalNature.isValid("206-2")).toBe(true);
    expect(legalNature.isValid("2062")).toBe(true);
    expect(legalNature.isValid("20 62")).toBe(true);
    expect(legalNature.isValid("-2062-")).toBe(true);
    expect(legalNature.isValid(" 1015 ")).toBe(true);
  });

  it("rejects a code that is not printed in the table, and a value of the wrong shape", () => {
    expect(legalNature.isValid("2063")).toBe(false);
    expect(legalNature.isValid("1014")).toBe(false);
    expect(legalNature.isValid("206")).toBe(false);
    expect(legalNature.isValid("206/2")).toBe(false);
    expect(legalNature.isValid("２０６２")).toBe(false);
    expect(legalNature.isValid("")).toBe(false);
  });

  it("gives false, not a throw, for a value that is not a string or is over 256 code points", () => {
    expect(legalNature.isValid(null as unknown as string)).toBe(false);
    expect(legalNature.isValid(2062 as unknown as string)).toBe(false);
    expect(legalNature.isValid(`2062${" ".repeat(252)}`)).toBe(true);
    expect(legalNature.isValid(`2062${" ".repeat(253)}`)).toBe(false);
  });

  it("returns the record of a code, or null", () => {
    expect(legalNature.get("206-2")).toEqual({
      code: "2062",
      description: "Sociedade Empresária Limitada",
      category: "2",
    });
    expect(legalNature.get("5037")).toMatchObject({ category: "5" });
    expect(legalNature.get("2063")).toBeNull();
    expect(legalNature.get("206")).toBeNull();
    expect(legalNature.get(null as unknown as string)).toBeNull();
  });

  it("gives the name of a code, or null", () => {
    expect(legalNature.getDescription("1015")).toBe("Órgão Público do Poder Executivo Federal");
    expect(legalNature.getDescription("2063")).toBeNull();
    expect(legalNature.getDescription("")).toBeNull();
  });
});

describe("legalNature: format, parse and generate", () => {
  it("formats as NNN-D and names R8 for any shape failure, a non-text value included", () => {
    expect(legalNature.format("2062")).toBe("206-2");
    expect(legalNature.format(" 2 0 6 2 ")).toBe("206-2");
    expect(legalNature.format("2063")).toBe("206-3");
    expect(thrown(() => legalNature.format("206"))).toMatchObject({
      kind: "invalid_input",
      rule: "legalNature.R8",
    });
    expect(thrown(() => legalNature.format(null as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "legalNature.R8",
    });
  });

  it("parses to the four digits", () => {
    expect(legalNature.parse("206-2")).toBe("2062");
    expect(thrown(() => legalNature.parse("206/2"))).toMatchObject({
      kind: "invalid_input",
      rule: "legalNature.R8",
    });
  });

  it("generates a code that isValid accepts", () => {
    for (let i = 0; i < 50; i += 1) {
      expect(legalNature.isValid(legalNature.generate())).toBe(true);
    }
  });
});

describe("legalNature: lists", () => {
  it("lists the 92 codes in ascending order", () => {
    const all = legalNature.list();
    expect(all).toHaveLength(92);
    const codes = all.map((r) => r.code);
    expect(codes).toEqual([...codes].sort((a, b) => a.localeCompare(b)));
  });

  it("lists one category, and rejects anything that is not 1 to 5 with invalid_argument", () => {
    expect(legalNature.listByCategory("5").map((r) => r.code)).toEqual(["5010", "5029", "5037"]);
    expect(legalNature.listByCategory(" 4 ")).toHaveLength(6);
    for (const bad of ["6", "", "10", "01", "１", null]) {
      expect(thrown(() => legalNature.listByCategory(bad as unknown as string))).toMatchObject({
        kind: "invalid_argument",
        rule: "legalNature.R10",
        field: "category",
      });
    }
  });
});
