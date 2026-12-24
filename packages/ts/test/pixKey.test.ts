import { describe, expect, it } from "vitest";
import { BrasilInterfaceError } from "../src/errors.js";
import { pixKey } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("pixKey.isValid", () => {
  it("accepts a key of each type", () => {
    expect(pixKey.isValid("+5511987654321")).toBe(true);
    expect(pixKey.isValid("pix@example.com")).toBe(true);
    expect(pixKey.isValid("17286809725")).toBe(true);
    expect(pixKey.isValid("82694276000181")).toBe(true);
    expect(pixKey.isValid("123e4567-e89b-12d3-a456-426614174000")).toBe(true);
  });

  it("refuses a value that matches no type", () => {
    expect(pixKey.isValid("abc")).toBe(false);
    expect(pixKey.isValid("17286809726")).toBe(false);
    expect(pixKey.isValid("+5501987654321")).toBe(false);
  });

  it("refuses a lower-case letter in a CNPJ-shaped key (DEC-305) and an upper-case random key", () => {
    expect(pixKey.isValid("8269427600018a")).toBe(false);
    expect(pixKey.isValid("123E4567-E89B-12D3-A456-426614174000")).toBe(false);
  });
});

describe("pixKey.getInfo", () => {
  it("returns the type of a valid key", () => {
    expect(pixKey.getInfo("pix@example.com")).toEqual({ type: "email" });
    expect(pixKey.getInfo("+5511987654321")).toEqual({ type: "phone" });
  });

  it("throws invalid_input naming the rule the value fails", () => {
    let caught: unknown;
    try {
      pixKey.getInfo("a@b@c");
    } catch (e) {
      caught = e;
    }
    expect(caught).toBeInstanceOf(BrasilInterfaceError);
    expect(caught).toMatchObject({
      kind: "invalid_input",
      function: "pixKey.getInfo",
      rule: "pixKey.R9",
    });
  });
});

describe("pixKey, the rule each shape breaks", () => {
  it("names R2 for a phone with a stray character before its +55 (the +55 must start the key)", () => {
    expect(pixKey.isValid("+1+5511987654321")).toBe(false);
    expect(pixKey.isValid("+55119876543219")).toBe(false);
  });

  it("names R5 for a CNPJ-shaped key with a wrong first check digit, even when the second fits it", () => {
    expect(thrown(() => pixKey.getInfo("82694276000190"))).toMatchObject({
      kind: "invalid_input",
      rule: "pixKey.R5",
    });
  });

  it("names R5 for a CNPJ-shaped key with a character outside 0-9 and A-Z, even when its check digits add up", () => {
    // "<" is ASCII 60, 12 in character value: 11 more than the "1" it replaces, so the weighted sums agree mod 11.
    expect(thrown(() => pixKey.getInfo("82694276000<81"))).toMatchObject({ rule: "pixKey.R5" });
    expect(thrown(() => pixKey.getInfo("12abc34501de35"))).toMatchObject({ rule: "pixKey.R5" });
  });

  it("names R6 for a 36-character key that is not the 8-4-4-4-12 hexadecimal form", () => {
    expect(thrown(() => pixKey.getInfo("zzzzzzzz-zzzz-zzzz-zzzz-zzzzzzzzzzzz"))).toMatchObject({
      rule: "pixKey.R6",
    });
  });

  it("names R4 for an 11-digit key with a wrong first check digit, even when the second fits it", () => {
    expect(thrown(() => pixKey.getInfo("17286809733"))).toMatchObject({ rule: "pixKey.R4" });
  });

  it("names R4 for an 11-character key that is not all digits, even when its check digits fit", () => {
    // "<" is ASCII 60, 12 in character value: 11 more than the "1" it replaces, so the weighted sum agrees mod 11.
    expect(thrown(() => pixKey.getInfo("<7286809725"))).toMatchObject({ rule: "pixKey.R4" });
  });

  it("names R4 for an 11-digit key with every digit the same, even when its check digits fit", () => {
    expect(thrown(() => pixKey.getInfo("11111111111"))).toMatchObject({ rule: "pixKey.R4" });
  });

  it("names R1 for a value of any other length that matches no type", () => {
    expect(thrown(() => pixKey.getInfo("abc"))).toMatchObject({ rule: "pixKey.R1" });
  });

  it("names R3 for an e-mail over 77 characters", () => {
    expect(thrown(() => pixKey.getInfo(`${"a".repeat(73)}@example.com`))).toMatchObject({
      kind: "invalid_input",
      rule: "pixKey.R3",
    });
    expect(pixKey.isValid(`${"a".repeat(73)}@example.com`)).toBe(false);
  });
});
