import { describe, expect, it } from "vitest";
import { cep } from "../src/index.js";
import { thrown } from "./helpers.js";

const MASKED = /^\d{5}-\d{3}$/u;
const EIGHT_DIGITS = /^\d{8}$/u;

describe("cep", () => {
  it("accepts 8 digits after normalisation and rejects everything else", () => {
    expect(cep.isValid("01311-000")).toBe(true);
    expect(cep.isValid(" 01310.100 ")).toBe(true);
    expect(cep.isValid("1310100")).toBe(false);
    expect(cep.isValid("01310/100")).toBe(false);
    expect(cep.isValid("")).toBe(false);
  });

  it("gives false, not a throw, for a value that is not a string", () => {
    expect(cep.isValid(1_310_100 as unknown as string)).toBe(false);
    expect(cep.isValid(undefined as unknown as string)).toBe(false);
  });

  it("formats as 00000-000", () => {
    expect(cep.format("01310100")).toBe("01310-100");
    expect(cep.format("01310-100")).toBe("01310-100");
  });

  it("names the rule each wrong shape breaks: length R1, symbol R2, letter R3", () => {
    expect(thrown(() => cep.format("1310100"))).toMatchObject({
      kind: "invalid_input",
      rule: "cep.R1",
    });
    expect(thrown(() => cep.format(""))).toMatchObject({ kind: "invalid_input", rule: "cep.R1" });
    expect(thrown(() => cep.format(`01311-000${" ".repeat(250)}x`))).toMatchObject({
      rule: "cep.R1",
    });
    expect(thrown(() => cep.format("01310/100"))).toMatchObject({
      kind: "invalid_input",
      rule: "cep.R2",
    });
    expect(thrown(() => cep.format("01310-10a"))).toMatchObject({
      kind: "invalid_input",
      rule: "cep.R3",
    });
    expect(thrown(() => cep.format("０１３１０１００"))).toMatchObject({
      kind: "invalid_input",
      rule: "cep.R2",
    });
  });

  it("gives invalid_input with rule cep.R1 for a value that is not a string", () => {
    expect(thrown(() => cep.format(1_310_100 as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "cep.R1",
    });
  });

  it("generates 8 digits, and a mask when formatted is true", () => {
    for (let i = 0; i < 50; i += 1) {
      expect(cep.isValid(cep.generate())).toBe(true);
    }
    expect(cep.generate()).toMatch(EIGHT_DIGITS);
    expect(cep.generate({ formatted: false })).toMatch(EIGHT_DIGITS);
    expect(cep.generate({ formatted: true })).toMatch(MASKED);
  });

  it("raises invalid_argument for a bad option, naming it", () => {
    expect(thrown(() => cep.generate({ formatted: "yes" } as never))).toMatchObject({
      kind: "invalid_argument",
      function: "cep.generate",
      field: "formatted",
      rule: "C-OPT-2",
    });
    expect(thrown(() => cep.generate({ obfusc: true } as never))).toMatchObject({
      kind: "invalid_argument",
      function: "cep.generate",
      field: "obfusc",
    });
  });
});
