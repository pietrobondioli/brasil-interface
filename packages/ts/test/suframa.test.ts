import { describe, expect, it } from "vitest";
import { suframa } from "../src/index.js";
import { thrown } from "./helpers.js";

const NINE_DIGITS = /^[0-9]{9}$/u;

describe("suframa", () => {
  it("accepts the worked examples of the check digit (R5)", () => {
    expect(suframa.isValid("200123459")).toBe(true);
    expect(suframa.isValid("010234560")).toBe(true);
    expect(suframa.isValid("600100235")).toBe(true);
  });

  it("pads an 8-digit value to 9 before the check (R3), and trims the ends", () => {
    expect(suframa.isValid("10234560")).toBe(true);
    expect(suframa.isValid(" 200123459\n")).toBe(true);
    expect(suframa.isValid("12345678")).toBe(false);
  });

  it("rejects a wrong check digit, a 00 prefix even with a right check digit, and a wrong length", () => {
    expect(suframa.isValid("200123450")).toBe(false);
    expect(suframa.isValid("001234560")).toBe(false);
    expect(suframa.isValid("1234567890")).toBe(false);
    expect(suframa.isValid("")).toBe(false);
  });

  it("refuses a separator or a space inside the value (DEC-155)", () => {
    expect(suframa.isValid("20.012.345-9")).toBe(false);
    expect(suframa.isValid("200 123 459")).toBe(false);
  });

  it("gives false, not a throw, for a value that is not a string", () => {
    expect(suframa.isValid(200_123_459 as unknown as string)).toBe(false);
    expect(suframa.isValid(undefined as unknown as string)).toBe(false);
  });

  it("format and parse return the 9-digit canonical form without checking the check digit, and refuse a 00 prefix", () => {
    expect(suframa.format("12345678")).toBe("012345678");
    expect(suframa.parse("12345678")).toBe("012345678");
    expect(suframa.format("200123450")).toBe("200123450");
    expect(thrown(() => suframa.format("001234560"))).toMatchObject({
      kind: "invalid_input",
      rule: "suframa.R4",
    });
    expect(thrown(() => suframa.parse("001234560"))).toMatchObject({
      kind: "invalid_input",
      rule: "suframa.R4",
    });
  });

  it("names the rule each wrong shape breaks: a separator R2, a letter or a length R1", () => {
    expect(thrown(() => suframa.format("20.012.345-9"))).toMatchObject({
      kind: "invalid_input",
      rule: "suframa.R2",
    });
    expect(thrown(() => suframa.parse("12345678A"))).toMatchObject({
      kind: "invalid_input",
      rule: "suframa.R1",
    });
    expect(thrown(() => suframa.parse("1234567890"))).toMatchObject({
      kind: "invalid_input",
      rule: "suframa.R1",
    });
    expect(thrown(() => suframa.parse(""))).toMatchObject({
      kind: "invalid_input",
      rule: "suframa.R1",
    });
    expect(thrown(() => suframa.format(12_345_678 as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "suframa.R1",
    });
  });

  it("generates values that pass isValid, with no 00 prefix", () => {
    for (let i = 0; i < 200; i += 1) {
      const v = suframa.generate();
      expect(v).toMatch(NINE_DIGITS);
      expect(v.startsWith("00")).toBe(false);
      expect(suframa.isValid(v)).toBe(true);
    }
  });
});
