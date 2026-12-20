import { describe, expect, it } from "vitest";
import { cnpj } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("cnpj", () => {
  it("accepts numeric and alphanumeric forms", () => {
    expect(cnpj.isValid("11.222.333/0001-81")).toBe(true);
    expect(cnpj.isValid("12.abc.345/01de-35")).toBe(true);
    expect(cnpj.isValid("12ABC34501DE36")).toBe(false);
  });

  it("formats and parses to the canonical upper-case form", () => {
    expect(cnpj.format("12abc34501de35")).toBe("12.ABC.345/01DE-35");
    expect(cnpj.parse("12.ABC.345/01DE-35")).toBe("12ABC34501DE35");
  });

  it("splits getInfo into root, branch and check digits", () => {
    expect(cnpj.getInfo("12ABC34501DE35")).toEqual({
      root: "12ABC345",
      branch: "01DE",
      checkDigits: "35",
    });
  });

  it("generates values that pass isValid", () => {
    expect(cnpj.isValid(cnpj.generate())).toBe(true);
    expect(thrown(() => cnpj.format("12ABC34501DEA5"))).toMatchObject({ kind: "invalid_input" });
  });
});
