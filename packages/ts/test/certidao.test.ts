import { describe, expect, it } from "vitest";
import { certidao } from "../src/index.js";
import { thrown } from "./helpers.js";

const CNM = "1234562000000188";
const MASKED = "123456.2.0000001-88";

describe("certidao", () => {
  it("formats the 16 digits as CCCCCC.L.NNNNNNN-DD and parses the mask back", () => {
    expect(certidao.format(CNM)).toBe(MASKED);
    expect(certidao.format(MASKED)).toBe(MASKED);
    expect(certidao.parse(MASKED)).toBe(CNM);
    expect(certidao.parse(` ${CNM}\n`)).toBe(CNM);
  });

  it("gives the four fields with getInfo, from the bare or the masked form", () => {
    const info = { cns: "123456", book: "2", number: "0000001", checkDigits: "88" };
    expect(certidao.getInfo(MASKED)).toEqual(info);
    expect(certidao.getInfo(CNM)).toEqual(info);
  });

  it("gives invalid_check_digit for DD that R4 does not give, and 98, not 01, when the remainder is 0 (DEC-293)", () => {
    expect(thrown(() => certidao.getInfo("123456.2.0000001-87"))).toMatchObject({
      kind: "invalid_check_digit",
      rule: "certidao.R4",
    });
    expect(thrown(() => certidao.getInfo("970000.2.0000042-01"))).toMatchObject({
      kind: "invalid_check_digit",
      rule: "certidao.R4",
    });
    expect(certidao.getInfo("970000.2.0000042-98").checkDigits).toBe("98");
  });

  it("format and parse do not check the check digits (R6, R7)", () => {
    expect(certidao.format("123456.2.0000001-87")).toBe("123456.2.0000001-87");
    expect(certidao.parse("123456.2.0000001-87")).toBe("1234562000000187");
  });

  it("refuses a separator in another place, a slash, or a space inside (R2, DEC-292, DEC-155)", () => {
    for (const bad of [
      "1234.56.2000000188",
      "123456/2/0000001-88",
      "123456.2.0000001 88",
      "123456.2.0000001-88.",
    ]) {
      expect(thrown(() => certidao.format(bad))).toMatchObject({
        kind: "invalid_input",
        rule: "certidao.R2",
      });
    }
  });

  it("refuses a space inside, a truncated mask, and a letter at either end of the 16 digits", () => {
    expect(thrown(() => certidao.parse("12345620 00000188"))).toMatchObject({
      rule: "certidao.R2",
    });
    expect(thrown(() => certidao.format("123456.2.0000001-"))).toMatchObject({
      rule: "certidao.R2",
    });
    expect(thrown(() => certidao.parse("A1234562000000188"))).toMatchObject({
      rule: "certidao.R1",
    });
    expect(thrown(() => certidao.parse("1234562000000188A"))).toMatchObject({
      rule: "certidao.R1",
    });
  });

  it("writes DD with a leading zero when the check digits are below 10", () => {
    expect(certidao.getInfo("1234562000002807").checkDigits).toBe("07");
    expect(certidao.format("1234562000002807")).toBe("123456.2.0000028-07");
  });

  it("refuses a book other than 2 or 3 (R3), and a wrong length or letters (R1)", () => {
    expect(thrown(() => certidao.parse("123456.4.0000001-88"))).toMatchObject({
      kind: "invalid_input",
      rule: "certidao.R3",
    });
    expect(thrown(() => certidao.format("123456.2.000001-88"))).toMatchObject({
      kind: "invalid_input",
      rule: "certidao.R2",
    });
    expect(thrown(() => certidao.parse("12345620000001AB"))).toMatchObject({
      kind: "invalid_input",
      rule: "certidao.R1",
    });
    expect(thrown(() => certidao.parse(""))).toMatchObject({
      kind: "invalid_input",
      rule: "certidao.R1",
    });
  });

  it("checks the shape before the check digit: a wrong book is invalid_input even with a wrong DD", () => {
    expect(thrown(() => certidao.getInfo("123456.4.0000001-87"))).toMatchObject({
      kind: "invalid_input",
    });
  });

  it("gives invalid_input, not a throw of another kind, for a value that is not a string", () => {
    expect(thrown(() => certidao.format(1_234_562_000_000_188 as unknown as string))).toMatchObject(
      {
        kind: "invalid_input",
        rule: "certidao.R1",
      },
    );
  });
});
