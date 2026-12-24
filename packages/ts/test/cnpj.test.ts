import { describe, expect, it } from "vitest";
import { cnpj } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("cnpj", () => {
  it("accepts numeric and alphanumeric forms", () => {
    expect(cnpj.isValid("82.694.276/0001-81")).toBe(true);
    expect(cnpj.isValid("12.abc.345/01de-35")).toBe(true);
    expect(cnpj.isValid("12ABC34501DE36")).toBe(false);
  });

  it("formats and parses to the canonical upper-case form", () => {
    expect(cnpj.format("12abc34501de35")).toBe("12.ABC.345/01DE-35");
    expect(cnpj.parse("12.ABC.345/01DE-35")).toBe("12ABC34501DE35");
  });

  it("generates values that pass isValid", () => {
    expect(cnpj.isValid(cnpj.generate())).toBe(true);
    expect(thrown(() => cnpj.format("12ABC34501DEA5"))).toMatchObject({ kind: "invalid_input" });
  });

  it("splits a valid value into root, branch and check digits", () => {
    expect(cnpj.getInfo("12.ABC.345/01DE-35")).toEqual({
      root: "12ABC345",
      branch: "01DE",
      checkDigits: "35",
    });
    expect(cnpj.getInfo("82694276000181")).toEqual({
      root: "82694276",
      branch: "0001",
      checkDigits: "81",
    });
  });

  it("names the rule of the wrong check digit", () => {
    expect(thrown(() => cnpj.getInfo("12ABC34501DE36"))).toMatchObject({
      kind: "invalid_check_digit",
      rule: "cnpj.R6",
    });
    expect(thrown(() => cnpj.getInfo("82694276000191"))).toMatchObject({
      kind: "invalid_check_digit",
      rule: "cnpj.R5",
    });
  });

  it("raises invalid_input for the wrong shape, before any check digit", () => {
    expect(thrown(() => cnpj.getInfo("12ABC34501DE3"))).toMatchObject({
      kind: "invalid_input",
      rule: "cnpj.R1",
    });
  });

  it("names R2 for a symbol, a non-ASCII letter included, and names generate in an option error", () => {
    expect(thrown(() => cnpj.parse("12ABC34501DE3+"))).toMatchObject({ rule: "cnpj.R2" });
    expect(thrown(() => cnpj.parse("12ABC34501DE3é"))).toMatchObject({ rule: "cnpj.R2" });
    expect(thrown(() => cnpj.generate({ formatted: "yes" } as never))).toMatchObject({
      kind: "invalid_argument",
      function: "cnpj.generate",
    });
    expect(thrown(() => cnpj.generate({ obfusc: true } as never))).toMatchObject({
      function: "cnpj.generate",
    });
  });
});
