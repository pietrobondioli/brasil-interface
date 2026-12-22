import { describe, expect, it } from "vitest";
import { nfeKey } from "../src/index.js";
import { thrown } from "./helpers.js";

const VALID = "35260711222333000181550010000000011000000013";
const ALNUM = "35260712ABC34501DE35550010000000011100000008";
const CPF = "35260700052998224725550010000000011100000009";
const SPACED = "3526 0711 2223 3300 0181 5500 1000 0000 0110 0000 0013";

describe("nfeKey", () => {
  it("accepts numeric, alphanumeric-CNPJ, CPF-issuer, spaced and lower-case keys with the check digit right", () => {
    expect(nfeKey.isValid(VALID)).toBe(true);
    expect(nfeKey.isValid(ALNUM)).toBe(true);
    expect(nfeKey.isValid(CPF)).toBe(true);
    expect(nfeKey.isValid(SPACED)).toBe(true);
    expect(nfeKey.isValid(ALNUM.toLowerCase())).toBe(true);
  });

  it("rejects a wrong check digit, a wrong length, another character, a letter in a digit position or an empty string", () => {
    expect(nfeKey.isValid("35260711222333000181550010000000011000000014")).toBe(false);
    expect(nfeKey.isValid(VALID.slice(0, 43))).toBe(false);
    expect(nfeKey.isValid(`${VALID}0`)).toBe(false);
    expect(nfeKey.isValid(`${VALID.slice(0, 4)}-${VALID.slice(4)}`)).toBe(false);
    expect(nfeKey.isValid(`A${VALID.slice(1)}`)).toBe(false);
    expect(nfeKey.isValid("")).toBe(false);
  });

  it("gives false, not a throw, for a value that is not a string or is over 256 characters", () => {
    expect(nfeKey.isValid(35_260_711_222_333 as unknown as string)).toBe(false);
    expect(nfeKey.isValid("1".repeat(257))).toBe(false);
  });

  it("formats in groups of four separated by spaces, without checking the check digit", () => {
    expect(nfeKey.format(VALID)).toBe(SPACED);
    expect(nfeKey.format(ALNUM.toLowerCase())).toBe(
      "3526 0712 ABC3 4501 DE35 5500 1000 0000 0111 0000 0008",
    );
    expect(nfeKey.format(VALID.slice(0, 43).concat("4"))).toBe(`${SPACED.slice(0, -1)}4`);
  });

  it("names the rule each wrong shape breaks: length R1, another character R2, a letter in a digit position R4", () => {
    expect(thrown(() => nfeKey.format(VALID.slice(0, 43)))).toMatchObject({
      kind: "invalid_input",
      rule: "nfeKey.R1",
    });
    expect(thrown(() => nfeKey.format(""))).toMatchObject({
      kind: "invalid_input",
      rule: "nfeKey.R1",
    });
    expect(thrown(() => nfeKey.parse(`${VALID.slice(0, 4)}-${VALID.slice(4)}`))).toMatchObject({
      kind: "invalid_input",
      rule: "nfeKey.R2",
    });
    expect(thrown(() => nfeKey.parse(`A${VALID.slice(1)}`))).toMatchObject({
      kind: "invalid_input",
      rule: "nfeKey.R4",
    });
    expect(thrown(() => nfeKey.parse(`\uff13${VALID.slice(1)}`))).toMatchObject({
      kind: "invalid_input",
      rule: "nfeKey.R4",
    });
  });

  it("gives invalid_input with rule nfeKey.R1 for a value that is not a string", () => {
    expect(thrown(() => nfeKey.format(35_260_711_222_333 as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "nfeKey.R1",
    });
    expect(thrown(() => nfeKey.getInfo(undefined as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "nfeKey.R1",
    });
  });

  it("parses to the 44-character canonical form without checking the check digit", () => {
    expect(nfeKey.parse(SPACED)).toBe(VALID);
    expect(nfeKey.parse(ALNUM.toLowerCase())).toBe(ALNUM);
    expect(nfeKey.parse("35260711222333000181550010000000011000000014")).toBe(
      "35260711222333000181550010000000011000000014",
    );
  });

  it("reads the fields of a valid key, with the year read as 20AA", () => {
    expect(nfeKey.getInfo(VALID)).toEqual({
      uf: "35",
      yearMonth: "2026-07",
      issuer: "11222333000181",
      model: "55",
      series: "001",
      number: "000000001",
      emissionType: "1",
      numericCode: "00000001",
      checkDigit: "3",
    });
    expect(nfeKey.getInfo(ALNUM).issuer).toBe("12ABC34501DE35");
    expect(nfeKey.getInfo(ALNUM).numericCode).toBe("10000000");
  });

  it("throws invalid_check_digit with rule nfeKey.R5 for a wrong check digit, and never returns partial info", () => {
    expect(
      thrown(() => nfeKey.getInfo("35260711222333000181550010000000011000000014")),
    ).toMatchObject({
      kind: "invalid_check_digit",
      rule: "nfeKey.R5",
    });
  });
});
