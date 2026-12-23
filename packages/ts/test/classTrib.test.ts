import { describe, expect, it } from "vitest";
import { classTrib } from "../src/index.js";

describe("classTrib", () => {
  it("accepts the six digits of a code, with spaces at any place and at the ends", () => {
    expect(classTrib.isValid("000001")).toBe(true);
    expect(classTrib.isValid(" 410999 ")).toBe(true);
    expect(classTrib.isValid("41 0999")).toBe(true);
    expect(classTrib.isValid("000006")).toBe(true);
  });

  it("rejects a code that is not on the page, a wrong length, a hyphen, a dot and a letter", () => {
    expect(classTrib.isValid("000007")).toBe(false);
    expect(classTrib.isValid("999999")).toBe(false);
    expect(classTrib.isValid("000-001")).toBe(false);
    expect(classTrib.isValid("000.001")).toBe(false);
    expect(classTrib.isValid("00001")).toBe(false);
    expect(classTrib.isValid("0000é1")).toBe(false);
    expect(classTrib.isValid("")).toBe(false);
    expect(classTrib.isValid(null as unknown as string)).toBe(false);
  });

  it("returns the record of a code, with its CST", () => {
    expect(classTrib.get("550029")).toEqual({
      code: "550029",
      description: "Zona de Processamento de Exportação",
      cst: "550",
      validFrom: "2026-01-01",
      validUntil: null,
    });
    expect(classTrib.get("41 0999")).toMatchObject({ code: "410999", cst: "410" });
  });

  it("keeps a row that ended on 2026-01-01 as valid, with its end date (C-SIG-11, DEC-245)", () => {
    expect(classTrib.isValid("220001")).toBe(true);
    expect(classTrib.get("220001")).toMatchObject({
      validFrom: "2025-05-05",
      validUntil: "2026-01-01",
    });
  });

  it("gives null for an unknown code and for a value that is not a string", () => {
    expect(classTrib.get("000007")).toBeNull();
    expect(classTrib.get("000-001")).toBeNull();
    expect(classTrib.get(null as unknown as string)).toBeNull();
  });
});
