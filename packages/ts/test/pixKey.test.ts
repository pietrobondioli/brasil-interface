import { describe, expect, it } from "vitest";
import { BrasilInterfaceError } from "../src/errors.js";
import { pixKey } from "../src/index.js";

describe("pixKey.isValid", () => {
  it("accepts a key of each type", () => {
    expect(pixKey.isValid("+5511987654321")).toBe(true);
    expect(pixKey.isValid("pix@example.com")).toBe(true);
    expect(pixKey.isValid("52998224725")).toBe(true);
    expect(pixKey.isValid("11222333000181")).toBe(true);
    expect(pixKey.isValid("123e4567-e89b-12d3-a456-426614174000")).toBe(true);
  });

  it("refuses a value that matches no type", () => {
    expect(pixKey.isValid("abc")).toBe(false);
    expect(pixKey.isValid("52998224726")).toBe(false);
    expect(pixKey.isValid("+5501987654321")).toBe(false);
  });

  it("refuses a lower-case letter in a CNPJ-shaped key (DEC-305) and an upper-case random key", () => {
    expect(pixKey.isValid("1122233300018a")).toBe(false);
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
