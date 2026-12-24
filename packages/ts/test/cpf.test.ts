import { describe, expect, it } from "vitest";
import { cpf } from "../src/index.js";
import { thrown } from "./helpers.js";

const MASKED = /^\d{3}\.\d{3}\.\d{3}-\d{2}$/u;

describe("cpf", () => {
  it("accepts masked and bare forms and rejects a wrong check digit", () => {
    expect(cpf.isValid("724.245.617-70")).toBe(true);
    expect(cpf.isValid(" 72424561770 ")).toBe(true);
    expect(cpf.isValid("72424561771")).toBe(false);
    expect(cpf.isValid("11111111111")).toBe(false);
  });

  it("obfuscates positions 1-3 and 10-11 on request", () => {
    expect(cpf.format("72424561770", { obfuscate: true })).toBe("***.245.617-**");
    expect(cpf.format("72424561770")).toBe("724.245.617-70");
  });

  it("generates values that pass isValid, masked or not", () => {
    expect(cpf.isValid(cpf.generate())).toBe(true);
    expect(cpf.generate({ formatted: true })).toMatch(MASKED);
  });

  it("reports the fiscal region and rejects a bad check digit in getInfo", () => {
    expect(cpf.getInfo("724.245.617-70")).toEqual({ fiscalRegion: "7", states: [] });
    expect(cpf.getInfo("12345678909")).toEqual({ fiscalRegion: "9", states: ["PR", "SC"] });
    expect(thrown(() => cpf.getInfo("72424561771"))).toMatchObject({
      kind: "invalid_check_digit",
      function: "cpf.getInfo",
    });
  });

  it("throws invalid_input for a wrong shape and invalid_argument for a bad option", () => {
    expect(thrown(() => cpf.parse("7242456172"))).toMatchObject({ kind: "invalid_input" });
    expect(thrown(() => cpf.format("72424561770", { obfuscate: "yes" as never }))).toMatchObject({
      kind: "invalid_argument",
    });
  });
});

describe("cpf getInfo rules", () => {
  it("names the check digit that is wrong, or the all-same rule (R3, R4, R5)", () => {
    expect(thrown(() => cpf.getInfo("72424561765"))).toMatchObject({ rule: "cpf.R3" });
    expect(thrown(() => cpf.getInfo("72424561771"))).toMatchObject({ rule: "cpf.R4" });
    expect(thrown(() => cpf.getInfo("11111111111"))).toMatchObject({ rule: "cpf.R5" });
  });
});
