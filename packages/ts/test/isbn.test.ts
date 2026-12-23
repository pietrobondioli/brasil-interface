import { describe, expect, it } from "vitest";
import { isbn } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("isbn", () => {
  it("accepts ISBN-13 with prefix 978 or 979 and the check digit right (R1 to R5)", () => {
    expect(isbn.isValid("978-92-95055-12-4")).toBe(true);
    expect(isbn.isValid("9780306406157")).toBe(true);
    expect(isbn.isValid("9791032305690")).toBe(true);
    expect(isbn.isValid("9780000000040")).toBe(true);
  });

  it("rejects a wrong check digit (R4)", () => {
    expect(isbn.isValid("9780306406158")).toBe(false);
    expect(isbn.isValid("9780000000041")).toBe(false);
  });

  it("accepts prefix 979 and rejects any other prefix (R3)", () => {
    expect(isbn.isValid("9791032305690")).toBe(true);
    expect(isbn.isValid("9770306406157")).toBe(false);
    expect(isbn.isValid("1234567890123")).toBe(false);
  });

  it("rejects ISBN-10, and any length other than 13 (R1, DEC-115)", () => {
    expect(isbn.isValid("0306406152")).toBe(false);
    expect(isbn.isValid("030640615X")).toBe(false);
    expect(isbn.isValid("978030640615")).toBe(false);
    expect(isbn.isValid("97803064061577")).toBe(false);
  });

  it("removes hyphens and spaces, anywhere, and rejects other characters (R2)", () => {
    expect(isbn.isValid("978-0-306-40615-7")).toBe(true);
    expect(isbn.isValid("978 0306406157")).toBe(true);
    expect(isbn.isValid("9780306406157 ")).toBe(true);
    expect(isbn.isValid("978.0306406157")).toBe(false);
    expect(isbn.isValid("９７８０３０６４０６１５７")).toBe(false);
  });

  it("rejects an empty string and a value over the 256 code point cap, and gives false for a non-string", () => {
    expect(isbn.isValid("")).toBe(false);
    expect(isbn.isValid("   ")).toBe(false);
    expect(isbn.isValid("9".repeat(257))).toBe(false);
    expect(isbn.isValid(9_780_306_406_157 as unknown as string)).toBe(false);
  });

  it("formats as 13 digits with no hyphens, checks the prefix and not the check digit (R3, R6)", () => {
    expect(isbn.format("978-92-95055-12-4")).toBe("9789295055124");
    expect(isbn.format("978-0-306-40615-7")).toBe("9780306406157");
    expect(isbn.format("9780306406158")).toBe("9780306406158");
    expect(thrown(() => isbn.format("9770306406157"))).toMatchObject({
      kind: "invalid_input",
      rule: "isbn.R3",
    });
  });

  it("parses to the 13-digit canonical form, checks the prefix and not the check digit (R3, R7)", () => {
    expect(isbn.parse("978 92 95055 12 4")).toBe("9789295055124");
    expect(isbn.parse("978-92-95055-12-4")).toBe("9789295055124");
    expect(thrown(() => isbn.parse("9770306406157"))).toMatchObject({
      kind: "invalid_input",
      rule: "isbn.R3",
    });
  });

  it("raises invalid_input from format and parse for ISBN-10 and for an empty value", () => {
    expect(thrown(() => isbn.format("0306406152"))).toMatchObject({
      kind: "invalid_input",
      rule: "isbn.R1",
    });
    expect(thrown(() => isbn.parse("030640615X"))).toMatchObject({ kind: "invalid_input" });
    expect(thrown(() => isbn.format(""))).toMatchObject({ kind: "invalid_input" });
    expect(thrown(() => isbn.format("97803064061X7"))).toMatchObject({
      kind: "invalid_input",
      rule: "isbn.R2",
    });
    expect(thrown(() => isbn.format("978030640615"))).toMatchObject({
      kind: "invalid_input",
      rule: "isbn.R1",
    });
  });

  it("gets the canonical form, prefix and check digit (R8)", () => {
    expect(isbn.getInfo("9780306406157")).toEqual({
      canonical: "9780306406157",
      prefix: "978",
      checkDigit: "7",
    });
    expect(isbn.getInfo("9791032305690")).toEqual({
      canonical: "9791032305690",
      prefix: "979",
      checkDigit: "0",
    });
    expect(isbn.getInfo("978-92-95055-12-4")).toEqual({
      canonical: "9789295055124",
      prefix: "978",
      checkDigit: "4",
    });
  });

  it("gives check digit 0 when the weighted sum is a multiple of 10 (R4)", () => {
    expect(isbn.getInfo("9780000000040").checkDigit).toBe("0");
  });

  it("raises invalid_input for a wrong prefix (R3) and invalid_check_digit for a wrong digit (R4)", () => {
    expect(thrown(() => isbn.getInfo("9770306406157"))).toMatchObject({
      kind: "invalid_input",
      rule: "isbn.R3",
    });
    expect(thrown(() => isbn.getInfo("9780306406158"))).toMatchObject({
      kind: "invalid_check_digit",
      rule: "isbn.R4",
    });
    expect(thrown(() => isbn.getInfo(""))).toMatchObject({
      kind: "invalid_input",
      rule: "isbn.R1",
    });
  });
});
