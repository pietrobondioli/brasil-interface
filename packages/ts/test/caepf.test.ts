import { describe, expect, it } from "vitest";
import { caepf } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("caepf", () => {
  it("accepts 14 digits with the check digits right, after normalisation", () => {
    expect(caepf.isValid("123.456.789/001-00")).toBe(true);
    expect(caepf.isValid(" 123 456 789 001 00 ")).toBe(true);
    expect(caepf.isValid("12345678900100")).toBe(true);
    expect(caepf.isValid("526.174.938/001-58")).toBe(true);
    expect(caepf.isValid("000.000.000/018-42")).toBe(true);
  });

  it("does not check positions 10-12, only the check digits", () => {
    expect(caepf.isValid("123.456.789/999-78")).toBe(true);
    expect(caepf.isValid("123.456.789/001-01")).toBe(false);
  });

  it("rejects a value of the wrong length, another character or an empty string", () => {
    expect(caepf.isValid("1234567890010")).toBe(false);
    expect(caepf.isValid("123456789001000")).toBe(false);
    expect(caepf.isValid("123_456_789_001_00")).toBe(false);
    expect(caepf.isValid("１２３４５６７８９００１００")).toBe(false);
    expect(caepf.isValid("")).toBe(false);
  });

  it("gives false, not a throw, for a value that is not a string", () => {
    expect(caepf.isValid(12_345_678_900_100 as unknown as string)).toBe(false);
    expect(caepf.isValid(undefined as unknown as string)).toBe(false);
  });
});

describe("caepf, format and parse", () => {
  it("formats as XXX.XXX.XXX/XXX-XX without checking the check digits", () => {
    expect(caepf.format("12345678900100")).toBe("123.456.789/001-00");
    expect(caepf.format(" 123.456.789/001-00 ")).toBe("123.456.789/001-00");
    expect(caepf.format("12345678900101")).toBe("123.456.789/001-01");
  });

  it("parses to the 14-digit canonical form without checking the check digits", () => {
    expect(caepf.parse("123.456.789/001-00")).toBe("12345678900100");
    expect(caepf.parse("12345678900101")).toBe("12345678900101");
  });

  it("names the rule each wrong shape breaks: length R1, any other character R2", () => {
    expect(thrown(() => caepf.format("123456789001"))).toMatchObject({
      kind: "invalid_input",
      rule: "caepf.R1",
    });
    expect(thrown(() => caepf.format(""))).toMatchObject({
      kind: "invalid_input",
      rule: "caepf.R1",
    });
    expect(thrown(() => caepf.format(`12345678900100${" ".repeat(250)}x`))).toMatchObject({
      rule: "caepf.R1",
    });
    expect(thrown(() => caepf.parse("1234567890010"))).toMatchObject({
      kind: "invalid_input",
      rule: "caepf.R1",
    });
    expect(thrown(() => caepf.parse("1234567890010A"))).toMatchObject({
      kind: "invalid_input",
      rule: "caepf.R2",
    });
    expect(thrown(() => caepf.parse("123_456_789_001_00"))).toMatchObject({
      kind: "invalid_input",
      rule: "caepf.R2",
    });
    expect(thrown(() => caepf.parse("１２３４５６７８９００１００"))).toMatchObject({
      kind: "invalid_input",
      rule: "caepf.R2",
    });
  });

  it("gives invalid_input with rule caepf.R1 for a value that is not a string", () => {
    expect(thrown(() => caepf.format(12_345_678_900_100 as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "caepf.R1",
    });
    expect(thrown(() => caepf.parse(12_345_678_900_100 as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "caepf.R1",
    });
  });
});

describe("caepf.parse, the whole value", () => {
  it("refuses 15 digits and a leading letter, as R1 and R2", () => {
    expect(thrown(() => caepf.parse("123456789001000"))).toMatchObject({ rule: "caepf.R1" });
    expect(thrown(() => caepf.parse("x12345678900100"))).toMatchObject({ rule: "caepf.R2" });
  });
});
