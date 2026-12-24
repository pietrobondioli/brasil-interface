import { describe, expect, it } from "vitest";
import { licensePlate } from "../src/index.js";
import { thrown } from "./helpers.js";

const MERCOSUL = /^[A-Z]{3}[0-9][A-Z][0-9]{2}$/u;
const LEGACY = /^[A-Z]{3}[0-9]{4}$/u;
const LEGACY_MASKED = /^[A-Z]{3}-[0-9]{4}$/u;

describe("licensePlate.isValid", () => {
  it("accepts both formats, with separators and lower case", () => {
    expect(licensePlate.isValid("ABC1D23")).toBe(true);
    expect(licensePlate.isValid("ABC1234")).toBe(true);
    expect(licensePlate.isValid("ABC-1234")).toBe(true);
    expect(licensePlate.isValid("abc1d23")).toBe(true);
    expect(licensePlate.isValid(" ABC1D23 ")).toBe(true);
  });

  it("rejects a letter in a digit position, a digit in a letter position, and other shapes", () => {
    expect(licensePlate.isValid("ABC1DE3")).toBe(false);
    expect(licensePlate.isValid("AB1C234")).toBe(false);
    expect(licensePlate.isValid("ABC123")).toBe(false);
    expect(licensePlate.isValid("ABC/1234")).toBe(false);
    expect(licensePlate.isValid("")).toBe(false);
    expect(licensePlate.isValid("XABC1234")).toBe(false);
  });

  it("gives false, not a throw, for a value that is not a string", () => {
    expect(licensePlate.isValid(1_234_567 as unknown as string)).toBe(false);
  });
});

describe("licensePlate.format", () => {
  it("formats the old format as AAA-1111 and keeps the Mercosul format", () => {
    expect(licensePlate.format("ABC1234")).toBe("ABC-1234");
    expect(licensePlate.format("abc1d23")).toBe("ABC1D23");
    expect(licensePlate.format("ABC-1234")).toBe("ABC-1234");
  });

  it("names the rule each wrong shape breaks", () => {
    expect(thrown(() => licensePlate.format("ABC123"))).toMatchObject({
      kind: "invalid_input",
      function: "licensePlate.format",
      rule: "licensePlate.R1",
    });
    expect(thrown(() => licensePlate.format(""))).toMatchObject({ rule: "licensePlate.R1" });
    expect(thrown(() => licensePlate.format("ABC/1234"))).toMatchObject({
      rule: "licensePlate.R2",
    });
    expect(thrown(() => licensePlate.format("ABC1Ç23"))).toMatchObject({ rule: "licensePlate.R2" });
    expect(thrown(() => licensePlate.format("ÇABC/1234"))).toMatchObject({
      rule: "licensePlate.R2",
    });
    expect(thrown(() => licensePlate.format("ABC1DE3"))).toMatchObject({ rule: "licensePlate.R4" });
    expect(thrown(() => licensePlate.format("AB1C234"))).toMatchObject({ rule: "licensePlate.R4" });
  });

  it("gives invalid_input for a value that is not a string", () => {
    expect(thrown(() => licensePlate.format(null as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "licensePlate.R1",
    });
  });
});

describe("licensePlate.getFormat", () => {
  it("returns the format of a valid plate", () => {
    expect(licensePlate.getFormat("ABC1D23")).toEqual({ format: "mercosul" });
    expect(licensePlate.getFormat("abc1d23")).toEqual({ format: "mercosul" });
    expect(licensePlate.getFormat("ABC-1234")).toEqual({ format: "legacy" });
  });

  it("raises invalid_input for a value of neither format", () => {
    expect(thrown(() => licensePlate.getFormat("ABC1DE3"))).toMatchObject({
      kind: "invalid_input",
      function: "licensePlate.getFormat",
    });
  });
});

describe("licensePlate.convertToMercosul", () => {
  it("turns the 5th digit of an old plate into the letter at its index", () => {
    expect(licensePlate.convertToMercosul("ABC1234")).toBe("ABC1C34");
    expect(licensePlate.convertToMercosul("ABC-1034")).toBe("ABC1A34");
    expect(licensePlate.convertToMercosul("abc1934")).toBe("ABC1J34");
  });

  it("returns a Mercosul plate unchanged", () => {
    expect(licensePlate.convertToMercosul("ABC1D23")).toBe("ABC1D23");
  });

  it("raises invalid_input for a value of neither format", () => {
    expect(thrown(() => licensePlate.convertToMercosul("ABC123"))).toMatchObject({
      kind: "invalid_input",
      function: "licensePlate.convertToMercosul",
      rule: "licensePlate.R1",
    });
  });
});

describe("licensePlate.generate", () => {
  it("generates Mercosul plates by default, valid under isValid", () => {
    for (let i = 0; i < 50; i += 1) {
      const plate = licensePlate.generate();
      expect(plate).toMatch(MERCOSUL);
      expect(licensePlate.isValid(plate)).toBe(true);
    }
  });

  it("generates old-format plates for plateFormat legacy", () => {
    for (let i = 0; i < 50; i += 1) {
      const plate = licensePlate.generate({ plateFormat: "legacy" });
      expect(plate).toMatch(LEGACY);
      expect(licensePlate.getFormat(plate)).toEqual({ format: "legacy" });
    }
  });

  it("uses the display mask when formatted is true", () => {
    expect(licensePlate.generate({ formatted: true, plateFormat: "legacy" })).toMatch(
      LEGACY_MASKED,
    );
    expect(licensePlate.generate({ formatted: true })).toMatch(MERCOSUL);
    expect(licensePlate.generate({ formatted: false })).toMatch(MERCOSUL);
  });

  it("raises invalid_argument for a bad option, naming it", () => {
    expect(thrown(() => licensePlate.generate({ formatted: "yes" } as never))).toMatchObject({
      kind: "invalid_argument",
      function: "licensePlate.generate",
      field: "formatted",
      rule: "C-OPT-2",
    });
    expect(thrown(() => licensePlate.generate({ plateFormat: "mercosu" } as never))).toMatchObject({
      kind: "invalid_argument",
      field: "plateFormat",
      rule: "C-OPT-2",
    });
    expect(thrown(() => licensePlate.generate({ obfuscate: true } as never))).toMatchObject({
      kind: "invalid_argument",
      function: "licensePlate.generate",
      field: "obfuscate",
    });
  });

  it("parse gives the canonical form of a valid plate and names R4 or R2 for an invalid one", () => {
    expect(licensePlate.parse("abc-1d23")).toBe("ABC1D23");
    expect(licensePlate.parse("ABC1234")).toBe("ABC1234");
    expect(thrown(() => licensePlate.parse("ABC1DE3"))).toMatchObject({
      kind: "invalid_input",
      rule: "licensePlate.R4",
    });
    expect(thrown(() => licensePlate.parse("ABC1D2!"))).toMatchObject({
      kind: "invalid_input",
      rule: "licensePlate.R2",
    });
  });
});
