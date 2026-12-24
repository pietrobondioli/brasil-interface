import { describe, expect, it } from "vitest";
import { cpf } from "../src/index.js";
import { thrown } from "./helpers.js";

const MASKED = /^\d{3}\.\d{3}\.\d{3}-\d{2}$/u;

describe("cpf", () => {
  it("accepts masked and bare forms and rejects a wrong check digit", () => {
    expect(cpf.isValid("172.868.097-25")).toBe(true);
    expect(cpf.isValid(" 17286809725 ")).toBe(true);
    expect(cpf.isValid("17286809726")).toBe(false);
    expect(cpf.isValid("11111111111")).toBe(false);
  });

  it("obfuscates positions 1-3 and 10-11 on request", () => {
    expect(cpf.format("17286809725", { obfuscate: true })).toBe("***.868.097-**");
    expect(cpf.format("17286809725")).toBe("172.868.097-25");
  });

  it("generates values that pass isValid, masked or not", () => {
    expect(cpf.isValid(cpf.generate())).toBe(true);
    expect(cpf.generate({ formatted: true })).toMatch(MASKED);
  });

  it("reports the fiscal region and rejects a bad check digit in getInfo", () => {
    expect(cpf.getInfo("172.868.097-25")).toEqual({ fiscalRegion: "7", states: [] });
    expect(cpf.getInfo("12345678909")).toEqual({ fiscalRegion: "9", states: ["PR", "SC"] });
    expect(thrown(() => cpf.getInfo("17286809726"))).toMatchObject({
      kind: "invalid_check_digit",
      function: "cpf.getInfo",
    });
  });

  it("throws invalid_input for a wrong shape and invalid_argument for a bad option", () => {
    expect(thrown(() => cpf.parse("1728680972"))).toMatchObject({ kind: "invalid_input" });
    expect(thrown(() => cpf.format("17286809725", { obfuscate: "yes" as never }))).toMatchObject({
      kind: "invalid_argument",
    });
  });
});

describe("cpf getInfo rules", () => {
  it("names the check digit that is wrong, or the all-same rule (R3, R4, R5)", () => {
    expect(thrown(() => cpf.getInfo("48303624765"))).toMatchObject({ rule: "cpf.R3" });
    expect(thrown(() => cpf.getInfo("17286809726"))).toMatchObject({ rule: "cpf.R4" });
    expect(thrown(() => cpf.getInfo("11111111111"))).toMatchObject({ rule: "cpf.R5" });
  });
});

describe("cpf, a letter next to 11 digits and the option errors", () => {
  it("refuses a letter before or after 11 digits, even when those digits are a CPF (R1)", () => {
    expect(cpf.isValid("A00000000600")).toBe(false);
    expect(cpf.isValid("17286809725A")).toBe(false);
    expect(thrown(() => cpf.parse("17286809725A"))).toMatchObject({ rule: "cpf.R1" });
  });

  it("names the function in an unknown option error, for format and generate", () => {
    expect(thrown(() => cpf.format("17286809725", { obfusc: true } as never))).toMatchObject({
      kind: "invalid_argument",
      function: "cpf.format",
    });
    expect(thrown(() => cpf.generate({ formatted: "yes" } as never))).toMatchObject({
      kind: "invalid_argument",
      function: "cpf.generate",
    });
    expect(thrown(() => cpf.generate({ obfusc: true } as never))).toMatchObject({
      function: "cpf.generate",
    });
  });
});
