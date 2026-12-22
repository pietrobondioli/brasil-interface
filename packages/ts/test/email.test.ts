import { describe, expect, it } from "vitest";
import { email } from "../src/index.js";

describe("email.isValid", () => {
  it("accepts an address with a local part, one @ and a domain", () => {
    expect(email.isValid("pietro@example.com")).toBe(true);
    expect(email.isValid("USER@EXAMPLE.COM")).toBe(true);
    expect(email.isValid("a@b")).toBe(true);
    expect(email.isValid("user@192.168.0.1")).toBe(true);
    expect(email.isValid("a..b@example.com")).toBe(true);
  });

  it("trims the value before the check", () => {
    expect(email.isValid("  user@example.com\t")).toBe(true);
  });

  it("rejects a label that starts or ends with a hyphen, or is 64 characters", () => {
    expect(email.isValid("user@-example.com")).toBe(false);
    expect(email.isValid("user@example-.com")).toBe(false);
    expect(email.isValid(`user@${"a".repeat(63)}.com`)).toBe(true);
    expect(email.isValid(`user@${"a".repeat(64)}.com`)).toBe(false);
  });

  it("rejects a second @, a quoted local part, spaces and non-ASCII letters", () => {
    expect(email.isValid("a@b@c")).toBe(false);
    expect(email.isValid('"a b"@example.com')).toBe(false);
    expect(email.isValid("user name@example.com")).toBe(false);
    expect(email.isValid("usuário@exemplo.com.br")).toBe(false);
    expect(email.isValid("user@example.com.")).toBe(false);
  });

  it("gives false for an empty value and for one over 256 characters", () => {
    expect(email.isValid("")).toBe(false);
    expect(email.isValid("   ")).toBe(false);
    expect(email.isValid(`${"a".repeat(244)}@example.com`)).toBe(true);
    expect(email.isValid(`${"a".repeat(245)}@example.com`)).toBe(false);
  });

  it("gives false, not a throw, for a value that is not a string", () => {
    expect(email.isValid(7 as unknown as string)).toBe(false);
    expect(email.isValid(null as unknown as string)).toBe(false);
  });
});
