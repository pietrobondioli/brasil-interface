import { describe, expect, it } from "vitest";
import { rg } from "../src/index.js";
import { thrown } from "./helpers.js";

const SP_MASKED = /^[0-9]{2}\.[0-9]{3}\.[0-9]{3}-[0-9X]$/u;
const RJ_MASKED = /^[0-9]\.[0-9]{3}\.[0-9]{3}-[0-9]$/u;
const SP_BARE = /^[0-9]{8}[0-9X]$/u;
const MG_BARE = /^M[0-9]{8}$/u;
const ANY_BARE = /^(?:[0-9]{8}[0-9X]|[0-9]{8}|M[0-9]{8})$/u;
const UFS =
  "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split(" ");

describe("rg, SP", () => {
  it("accepts the check character, X included, after normalisation", () => {
    expect(rg.isValid("12.030.001-1", "SP")).toBe(true);
    expect(rg.isValid("120300011", "SP")).toBe(true);
    expect(rg.isValid("24.598.973-0", "SP")).toBe(true);
    expect(rg.isValid("24.598.981-X", "SP")).toBe(true);
    expect(rg.isValid("24.598.981-x", "SP")).toBe(true);
    expect(rg.isValid(" 12.030.001-1 ", "SP")).toBe(true);
    expect(rg.isValid("11.111.111-0", "SP")).toBe(true);
    expect(rg.isValid("12.345.678-2", "SP")).toBe(true);
  });

  it("rejects a wrong check character and a wrong shape", () => {
    expect(rg.isValid("24.598.981-1", "SP")).toBe(false);
    expect(rg.isValid("24.598.98X-1", "SP")).toBe(false);
    expect(rg.isValid("1203000111", "SP")).toBe(false);
    expect(rg.isValid("", "SP")).toBe(false);
  });

  it("formats with the SP mask and names R2 for a wrong shape", () => {
    expect(rg.format("120300011", "SP")).toBe("12.030.001-1");
    expect(rg.format("24.598.981-x", "SP")).toBe("24.598.981-X");
    expect(thrown(() => rg.format("24.598.98X-1", "SP"))).toMatchObject({
      kind: "invalid_input",
      rule: "rg.R2",
    });
    expect(thrown(() => rg.parse("", "SP"))).toMatchObject({
      kind: "invalid_input",
      rule: "rg.R2",
    });
  });

  it("parses to the 9-character canonical form, without checking the check character", () => {
    expect(rg.parse("12.030.001-1", "SP")).toBe("120300011");
    expect(rg.parse("12.030.001-2", "SP")).toBe("120300012");
  });
});

describe("rg, RJ", () => {
  it("accepts the check digit, and rejects a wrong one", () => {
    expect(rg.isValid("2.799.811-1", "RJ")).toBe(true);
    expect(rg.isValid("1.234.567-4", "RJ")).toBe(true);
    expect(rg.isValid("27998111", "RJ")).toBe(true);
    expect(rg.isValid("2.799.811-2", "RJ")).toBe(false);
  });

  it("formats with the RJ mask and names R4 for a wrong shape", () => {
    expect(rg.format("27998111", "RJ")).toBe("2.799.811-1");
    expect(thrown(() => rg.format("2.799.811", "RJ"))).toMatchObject({
      kind: "invalid_input",
      rule: "rg.R4",
    });
    expect(thrown(() => rg.parse("2.799.81X-1", "RJ"))).toMatchObject({
      kind: "invalid_input",
      rule: "rg.R4",
    });
  });
});

describe("rg, MG", () => {
  it("takes an optional M, and checks the 7 digits after it", () => {
    expect(rg.isValid("M27998111", "MG")).toBe(true);
    expect(rg.isValid("27998111", "MG")).toBe(true);
    expect(rg.isValid("m27998111", "MG")).toBe(true);
    expect(rg.isValid("M27998112", "MG")).toBe(false);
  });

  it("refuses a 9-digit value, even with the check digit off (R6)", () => {
    expect(rg.isValid("279981112", "MG", { checkDigit: false })).toBe(false);
    expect(thrown(() => rg.parse("279981112", "MG"))).toMatchObject({ rule: "rg.R6" });
  });

  it("canonicalises to M and 8 digits, unmasked", () => {
    expect(rg.parse("27998111", "MG")).toBe("M27998111");
    expect(rg.format("M27998111", "MG")).toBe("M27998111");
    expect(rg.format("27998111", "MG")).toBe("M27998111");
  });

  it("names R6 for a wrong shape", () => {
    expect(thrown(() => rg.format("M2799811", "MG"))).toMatchObject({
      kind: "invalid_input",
      rule: "rg.R6",
    });
  });
});

describe("rg, other UFs", () => {
  it("has no check digit: unsupported with checkDigit on, shape only with it off", () => {
    expect(thrown(() => rg.isValid("1234567890", "RS"))).toMatchObject({
      kind: "unsupported",
      rule: "rg.R9",
    });
    expect(thrown(() => rg.isValid("", "RS"))).toMatchObject({ kind: "unsupported" });
    expect(rg.isValid("1234567890", "RS", { checkDigit: false })).toBe(true);
    expect(rg.isValid("", "RS", { checkDigit: false })).toBe(false);
    expect(rg.isValid("12#4", "RS", { checkDigit: false })).toBe(false);
  });

  it("formats and parses to the normalised value, unmasked", () => {
    expect(rg.format("1234567890", "RS")).toBe("1234567890");
    expect(rg.parse("abc.123-x", "RS")).toBe("ABC123X");
    expect(rg.parse("abc 123", "rs")).toBe("ABC123");
  });

  it("names R8 for an empty value, or one with a character other than a letter or digit", () => {
    expect(thrown(() => rg.format("", "RS"))).toMatchObject({
      kind: "invalid_input",
      rule: "rg.R8",
    });
    expect(thrown(() => rg.parse("12#4", "RS"))).toMatchObject({
      kind: "invalid_input",
      rule: "rg.R8",
    });
  });

  it("accepts every one of the 27 UF codes", () => {
    for (const uf of UFS) {
      expect(() => rg.isValid("1", uf, { checkDigit: false })).not.toThrow();
    }
  });
});

describe("rg, values and UFs that are not strings", () => {
  it("gives false for a value that is not a string", () => {
    expect(rg.isValid(120_300_011 as unknown as string, "SP")).toBe(false);
    expect(rg.isValid(undefined as unknown as string, "RS", { checkDigit: false })).toBe(false);
  });

  it("names the shape rule of the UF for a value that is not a string", () => {
    expect(thrown(() => rg.format(1 as unknown as string, "SP"))).toMatchObject({ rule: "rg.R2" });
    expect(thrown(() => rg.parse(1 as unknown as string, "RJ"))).toMatchObject({ rule: "rg.R4" });
    expect(thrown(() => rg.parse(1 as unknown as string, "MG"))).toMatchObject({ rule: "rg.R6" });
    expect(thrown(() => rg.parse(1 as unknown as string, "RS"))).toMatchObject({ rule: "rg.R8" });
  });

  it("raises invalid_argument, field uf and rule rg.R1, for a UF that is not one of the 27", () => {
    for (const call of [
      () => rg.isValid("12.030.001-1", "XX"),
      () => rg.isValid("12.030.001-1", 1 as unknown as string),
      () => rg.format("12030001", "XX"),
      () => rg.parse("12030001", undefined as unknown as string),
    ]) {
      expect(thrown(call)).toMatchObject({
        kind: "invalid_argument",
        field: "uf",
        rule: "C-NORM-9",
      });
    }
  });

  it("checks the UF before the value", () => {
    expect(thrown(() => rg.format(1 as unknown as string, "XX"))).toMatchObject({
      kind: "invalid_argument",
    });
    expect(thrown(() => rg.isValid("", "XX"))).toMatchObject({ kind: "invalid_argument" });
  });
});

describe("rg.isValid options", () => {
  it("raises invalid_argument for a checkDigit that is not a boolean, before the UF is read", () => {
    expect(
      thrown(() => rg.isValid("12.030.001-1", "SP", { checkDigit: "yes" } as never)),
    ).toMatchObject({
      kind: "invalid_argument",
      field: "checkDigit",
      rule: "C-OPT-2",
    });
    expect(rg.isValid("12.030.001-1", "SP", { checkDigit: null } as never)).toBe(
      rg.isValid("12.030.001-1", "SP"),
    );
  });

  it("raises invalid_argument for an unknown key, or options that are not an object", () => {
    expect(
      thrown(() => rg.isValid("12.030.001-1", "SP", { mode: "strict" } as never)),
    ).toMatchObject({
      kind: "invalid_argument",
      function: "rg.isValid",
      field: "mode",
      rule: "C-OPT-1",
    });
    expect(thrown(() => rg.isValid("12.030.001-1", "SP", "yes" as never))).toMatchObject({
      kind: "invalid_argument",
      field: "options",
      rule: "C-OPT-1",
    });
  });
});

describe("rg.generate", () => {
  it("generates a valid RG of SP, RJ or MG when no UF is given", () => {
    for (let i = 0; i < 100; i += 1) {
      const value = rg.generate();
      expect(["SP", "RJ", "MG"].some((uf) => rg.isValid(value, uf))).toBe(true);
    }
  });

  it("picks SP, RJ and MG at random when no UF is given", () => {
    const shapes = new Set(
      Array.from({ length: 60 }, () => {
        const value = rg.generate();
        return value.startsWith("M") ? "MG" : value.length === 9 ? "SP" : "RJ";
      }),
    );
    expect(shapes).toEqual(new Set(["SP", "RJ", "MG"]));
  });

  it("generates the UF it is asked for, unmasked unless formatted", () => {
    for (let i = 0; i < 20; i += 1) {
      expect(rg.isValid(rg.generate({ uf: "SP" }), "SP")).toBe(true);
      expect(rg.isValid(rg.generate({ uf: "RJ" }), "RJ")).toBe(true);
      expect(rg.generate({ uf: "MG" })).toMatch(MG_BARE);
    }
    expect(rg.generate({ uf: "sp", formatted: false })).toMatch(SP_BARE);
    expect(rg.generate({})).toMatch(ANY_BARE);
  });

  it("masks SP and RJ when formatted is true, and not MG", () => {
    for (let i = 0; i < 20; i += 1) {
      expect(rg.generate({ uf: "SP", formatted: true })).toMatch(SP_MASKED);
      expect(rg.generate({ uf: "RJ", formatted: true })).toMatch(RJ_MASKED);
      expect(rg.generate({ uf: "MG", formatted: true })).toMatch(MG_BARE);
    }
  });

  it("raises invalid_argument for a UF that is not one of the 27, or not a string", () => {
    expect(thrown(() => rg.generate({ uf: "XX" }))).toMatchObject({
      kind: "invalid_argument",
      field: "uf",
      rule: "C-NORM-9",
    });
    expect(thrown(() => rg.generate({ uf: 1 } as never))).toMatchObject({
      kind: "invalid_argument",
      field: "uf",
      rule: "C-NORM-9",
    });
  });

  it("raises unsupported for a UF of the 27 that it does not generate", () => {
    expect(thrown(() => rg.generate({ uf: "RS" }))).toMatchObject({
      kind: "unsupported",
      rule: "rg.R10",
    });
  });

  it("raises invalid_argument for a bad formatted, or an unknown key", () => {
    expect(thrown(() => rg.generate({ formatted: "yes" } as never))).toMatchObject({
      kind: "invalid_argument",
      field: "formatted",
      rule: "C-OPT-2",
    });
    expect(thrown(() => rg.generate({ obfusc: true } as never))).toMatchObject({
      kind: "invalid_argument",
      function: "rg.generate",
      field: "obfusc",
    });
  });
});
