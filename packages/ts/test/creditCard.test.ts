import { describe, expect, it } from "vitest";
import { creditCard } from "../src/index.js";

describe("creditCard", () => {
  it("accepts a Luhn-valid number, with spaces between groups", () => {
    expect(creditCard.isValid("4242424242424242")).toBe(true);
    expect(creditCard.isValid(" 4242 4242 4242 4242 ")).toBe(true);
  });

  it("rejects a wrong check digit and separators other than the space", () => {
    expect(creditCard.isValid("4242424242424243")).toBe(false);
    expect(creditCard.isValid("4242-4242-4242-4242")).toBe(false);
    expect(creditCard.isValid("4242.4242.4242.4242")).toBe(false);
  });

  it("checks the length after normalisation: 12 to 19 digits", () => {
    expect(creditCard.isValid("424242424242")).toBe(true);
    expect(creditCard.isValid("42424242424")).toBe(false);
    expect(creditCard.isValid("42424242424242424242")).toBe(false);
  });

  it("gives false, never a throw, for a value that is not a card number", () => {
    expect(creditCard.isValid("")).toBe(false);
    expect(creditCard.isValid("4242a42424242424")).toBe(false);
    expect(creditCard.isValid(4242424242424242 as unknown as string)).toBe(false);
    expect(creditCard.isValid("4".repeat(257))).toBe(false);
  });
});
