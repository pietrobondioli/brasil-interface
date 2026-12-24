import { describe, expect, it } from "vitest";
import { iban } from "../src/index.js";
import { thrown } from "./helpers.js";

const VALID = "BR1800360305000010009795493C1";
const HOLDER_ZERO = "BR4500360305000010009795493C0";
const TYPE_ONE = "BR450036030500001000979549311";

describe("iban", () => {
  it("accepts a valid Brazilian IBAN, grouped or not, in any case", () => {
    expect(iban.isValid(VALID)).toBe(true);
    expect(iban.isValid("BR18 0036 0305 0000 1000 9795 493C 1")).toBe(true);
    expect(iban.isValid("br1800360305000010009795493c1")).toBe(true);
    expect(iban.isValid("BR9200000000000010000000001C1")).toBe(true);
  });

  it("accepts any ASCII letter or digit as the account type and the holder (DEC-107, DEC-108)", () => {
    expect(iban.isValid(HOLDER_ZERO)).toBe(true);
    expect(iban.isValid(TYPE_ONE)).toBe(true);
  });

  it("rejects a wrong check pair, and a pair out of the 02 to 98 range", () => {
    expect(iban.isValid("BR9800360305000010009795493C1")).toBe(false);
    expect(iban.isValid("BR0000360305000010009795493C1")).toBe(false);
    expect(iban.isValid("BR0100360305000010009795493C1")).toBe(false);
    expect(iban.isValid("BR1800360305000020009795493C1")).toBe(false);
  });

  it("rejects another country, a wrong length, a separator other than a space, and an empty string", () => {
    expect(iban.isValid("PT1800360305000010009795493C1")).toBe(false);
    expect(iban.isValid("BR1800360305000010009795493")).toBe(false);
    expect(iban.isValid("BR1800360305000010009795493C10")).toBe(false);
    expect(iban.isValid("BR18.0036.0305.0000.1000.9795.493C.1")).toBe(false);
    expect(iban.isValid("")).toBe(false);
    expect(iban.isValid(`BR${"1".repeat(255)}`)).toBe(false);
  });

  it("gives false, not a throw, for a value that is not a string", () => {
    expect(iban.isValid(29 as unknown as string)).toBe(false);
  });

  it("formats in groups of four, with the last group of one character", () => {
    expect(iban.format(VALID)).toBe("BR18 0036 0305 0000 1000 9795 493C 1");
    expect(iban.format("br1800360305000010009795493c1")).toBe(
      "BR18 0036 0305 0000 1000 9795 493C 1",
    );
    expect(iban.format("BR9800360305000010009795493C1")).toBe(
      "BR98 0036 0305 0000 1000 9795 493C 1",
    );
  });

  it("parses to the 29-character canonical form, without checking the check digits", () => {
    expect(iban.parse("BR18 0036 0305 0000 1000 9795 493C 1")).toBe(VALID);
    expect(iban.parse("BR9800360305000010009795493C1")).toBe("BR9800360305000010009795493C1");
  });

  it("names the failure: shape is invalid_input, and a wrong country or length is too", () => {
    expect(thrown(() => iban.format("BR180036030500001000979549"))).toMatchObject({
      kind: "invalid_input",
      rule: "iban.R1",
    });
    expect(thrown(() => iban.parse("XR1800360305000010009795493C1"))).toMatchObject({
      kind: "invalid_input",
      rule: "iban.R2",
    });
    expect(thrown(() => iban.parse(29 as unknown as string))).toMatchObject({
      kind: "invalid_input",
    });
  });

  it("returns the ISPB, branch, account, account type and holder of a valid IBAN", () => {
    expect(iban.getInfo("BR9200000000000010000000001C1")).toEqual({
      ispb: "00000000",
      branch: "00001",
      account: "0000000001",
      accountType: "C",
      holder: "1",
    });
    expect(iban.getInfo("br1800360305000010009795493c1")).toEqual({
      ispb: "00360305",
      branch: "00001",
      account: "0009795493",
      accountType: "C",
      holder: "1",
    });
    expect(iban.getInfo(HOLDER_ZERO).holder).toBe("0");
    expect(iban.getInfo(TYPE_ONE).accountType).toBe("1");
  });

  it("names the check that failed: R3 for a pair out of range, R4 for a wrong pair", () => {
    expect(thrown(() => iban.getInfo("BR0000360305000010009795493C1"))).toMatchObject({
      kind: "invalid_check_digit",
      rule: "iban.R3",
    });
    expect(thrown(() => iban.getInfo("BR9800360305000010009795493C1"))).toMatchObject({
      kind: "invalid_check_digit",
      rule: "iban.R4",
    });
  });

  it("gives invalid_input for a wrong shape in getInfo", () => {
    expect(thrown(() => iban.getInfo("PT1800360305000010009795493C1"))).toMatchObject({
      kind: "invalid_input",
      rule: "iban.R2",
    });
  });
});

describe("iban, the check pair and the shape at its edges", () => {
  it("reads A as 10 in the mod-97 check (iban.R4)", () => {
    expect(iban.isValid("BR3660701190000011234567890A1")).toBe(true);
  });

  it("names R3 for a pair out of 02 to 98 even when the mod-97 check holds (iban.R3)", () => {
    // Pair 00 and the body below make the whole number leave remainder 1, so only R3 fails.
    expect(iban.isValid(`BR00${"0".repeat(23)}76`)).toBe(false);
    expect(thrown(() => iban.getInfo(`BR00${"0".repeat(23)}76`))).toMatchObject({
      kind: "invalid_check_digit",
      rule: "iban.R3",
    });
  });

  it("accepts the pairs 02 and 98 at the ends of the range (iban.R3)", () => {
    expect(iban.isValid(`BR02${"0".repeat(23)}40`)).toBe(true);
    expect(iban.isValid(`BR98${"0".repeat(23)}58`)).toBe(true);
  });

  it("names R4 for a pair of 02 whose mod-97 check fails (iban.R4)", () => {
    expect(thrown(() => iban.getInfo(`BR02${"0".repeat(25)}`))).toMatchObject({
      kind: "invalid_check_digit",
      rule: "iban.R4",
    });
  });

  it("names R1 for one character before or after a valid IBAN (iban.R1)", () => {
    expect(thrown(() => iban.getInfo(`X${VALID}`))).toMatchObject({
      kind: "invalid_input",
      rule: "iban.R1",
    });
    expect(thrown(() => iban.getInfo(`${VALID}1`))).toMatchObject({
      kind: "invalid_input",
      rule: "iban.R1",
    });
  });
});

describe("iban, the shape rules for a value of 29 characters (iban.R2 to R9)", () => {
  it.each([
    ["AABR" + "0".repeat(25), "iban.R2"],
    ["BRAB" + "0".repeat(25), "iban.R3"],
    ["BR0A" + "0".repeat(25), "iban.R3"],
    ["BR00A" + "0".repeat(24), "iban.R5"],
    ["BR" + "0".repeat(10) + "A" + "0".repeat(16), "iban.R6"],
    ["BR" + "0".repeat(15) + "A" + "0".repeat(11), "iban.R7"],
    ["BR" + "0".repeat(25) + "!A", "iban.R8"],
    ["BR" + "0".repeat(25) + "A!", "iban.R9"],
  ])("names %s as %s", (value, rule) => {
    expect(thrown(() => iban.parse(value))).toMatchObject({ kind: "invalid_input", rule });
  });

  it("names a value of the wrong length as iban.R1 for parse", () => {
    expect(thrown(() => iban.parse("BR1"))).toMatchObject({
      kind: "invalid_input",
      rule: "iban.R1",
    });
  });

  it("refuses the pair 99 even when the mod-97 check holds (iban.R3)", () => {
    expect(iban.isValid("BR990000000000000000000000040")).toBe(false);
    expect(thrown(() => iban.getInfo("BR990000000000000000000000040"))).toMatchObject({
      kind: "invalid_check_digit",
      rule: "iban.R3",
    });
  });
});
