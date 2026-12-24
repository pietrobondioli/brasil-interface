import { describe, expect, it } from "vitest";
import { nfseKey } from "../src/index.js";
import { thrown } from "./helpers.js";

const VALID = "35503082299999999000191000000000012326100000045674";
const ALNUM = "35503082212ABC34501DE350000000000001260700001A1B23";
const CPF = "355030821000600000000600000000000001260700001A1B22";
const SERIES = "3550308229999999900019100000000001232610A000145678";
const GUIDE = "31062001251235800000112230000000173023019580208160";

describe("nfseKey", () => {
  it("accepts CNPJ, alphanumeric-CNPJ, CPF, letter-series, spaced and lower-case keys with the check digit right", () => {
    expect(nfseKey.isValid(VALID)).toBe(true);
    expect(nfseKey.isValid(ALNUM)).toBe(true);
    expect(nfseKey.isValid(CPF)).toBe(true);
    expect(nfseKey.isValid(SERIES)).toBe(true);
    expect(nfseKey.isValid(ALNUM.toLowerCase())).toBe(true);
    expect(nfseKey.isValid(`${VALID.slice(0, 7)} ${VALID.slice(7)}`)).toBe(true);
  });

  it("rejects a wrong check digit, a wrong length, the NFS prefix, an empty string, or a bad federal identifier", () => {
    expect(nfseKey.isValid(GUIDE)).toBe(false);
    expect(nfseKey.isValid(`NFS${VALID}`)).toBe(false);
    expect(nfseKey.isValid(VALID.slice(0, 49))).toBe(false);
    expect(nfseKey.isValid("")).toBe(false);
    expect(nfseKey.isValid(`${VALID.slice(0, 8)}3${VALID.slice(9)}`)).toBe(false);
    expect(nfseKey.isValid(`${CPF.slice(0, 12)}A${CPF.slice(13)}`)).toBe(false);
    expect(nfseKey.isValid("355030821123600000000600000000000001260700001A1B20")).toBe(false);
  });

  it("gives false, not a throw, for a value that is not a string or is over 256 characters", () => {
    expect(nfseKey.isValid(35_503_082_299_999 as unknown as string)).toBe(false);
    expect(nfseKey.isValid("1".repeat(257))).toBe(false);
  });

  it("parses to the 50-character canonical form without checking the check digit", () => {
    expect(nfseKey.parse(VALID)).toBe(VALID);
    expect(nfseKey.parse(`${VALID.slice(0, 7)} ${VALID.slice(7)}`)).toBe(VALID);
    expect(nfseKey.parse(GUIDE)).toBe(GUIDE);
    expect(nfseKey.parse(ALNUM.toLowerCase())).toBe(ALNUM);
  });

  it("names the rule each wrong shape breaks: length R1, another character R2, a letter in a digit position R4, a bad federal identifier R5", () => {
    expect(thrown(() => nfseKey.parse(`${VALID}0`))).toMatchObject({
      kind: "invalid_input",
      rule: "nfseKey.R1",
    });
    expect(thrown(() => nfseKey.parse(`NFS${VALID}`))).toMatchObject({
      kind: "invalid_input",
      rule: "nfseKey.R1",
    });
    expect(thrown(() => nfseKey.parse(`${VALID.slice(0, 7)}-${VALID.slice(7)}`))).toMatchObject({
      kind: "invalid_input",
      rule: "nfseKey.R2",
    });
    expect(thrown(() => nfseKey.parse(`A${VALID.slice(1)}`))).toMatchObject({
      kind: "invalid_input",
      rule: "nfseKey.R4",
    });
    expect(thrown(() => nfseKey.parse(`${VALID.slice(0, 8)}3${VALID.slice(9)}`))).toMatchObject({
      kind: "invalid_input",
      rule: "nfseKey.R5",
    });
    expect(thrown(() => nfseKey.parse(`${CPF.slice(0, 12)}A${CPF.slice(13)}`))).toMatchObject({
      kind: "invalid_input",
      rule: "nfseKey.R5",
    });
    expect(
      thrown(() => nfseKey.parse("355030821123600000000600000000000001260700001A1B20")),
    ).toMatchObject({
      kind: "invalid_input",
      rule: "nfseKey.R5",
    });
  });

  it("gives invalid_input with rule nfseKey.R1 for a value that is not a string", () => {
    expect(thrown(() => nfseKey.parse(35_503_082_299_999 as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "nfseKey.R1",
    });
    expect(thrown(() => nfseKey.getInfo(undefined as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "nfseKey.R1",
    });
  });

  it("reads the fields of a valid key, with the year read as 20AA", () => {
    expect(nfseKey.getInfo(VALID)).toEqual({
      municipalityCode: "3550308",
      environment: "2",
      federalIdKind: "2",
      federalId: "99999999000191",
      number: "0000000000123",
      yearMonth: "2026-10",
      series: "00000",
      randomCode: "4567",
      checkDigit: "4",
    });
    expect(nfseKey.getInfo(ALNUM)).toMatchObject({
      federalId: "12ABC34501DE35",
      series: "00001",
      randomCode: "A1B2",
      checkDigit: "3",
    });
    expect(nfseKey.getInfo(CPF).federalIdKind).toBe("1");
  });

  it("throws invalid_check_digit with rule nfseKey.R8 for a wrong check digit, and invalid_input for a bad federal identifier", () => {
    expect(thrown(() => nfseKey.getInfo(GUIDE))).toMatchObject({
      kind: "invalid_check_digit",
      rule: "nfseKey.R8",
    });
    expect(
      thrown(() => nfseKey.getInfo("355030821123600000000600000000000001260700001A1B20")),
    ).toMatchObject({
      kind: "invalid_input",
      rule: "nfseKey.R5",
    });
  });

  it("names the function and the reason in the message of a bad federal identifier (R5)", () => {
    expect(thrown(() => nfseKey.parse(`${VALID.slice(0, 8)}3${VALID.slice(9)}`))).toMatchObject({
      function: "nfseKey.parse",
      message: "nfseKey.parse: the federal identifier has the wrong shape",
    });
  });
});
