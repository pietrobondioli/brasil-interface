import { describe, expect, it } from "vitest";
import { passport } from "../src/index.js";
import { respond } from "../src/respond.js";
import { thrown } from "./helpers.js";

const SHAPE = /^[A-Z]{2}[0-9]{6}$/u;

describe("passport", () => {
  it("accepts two letters then six digits, after trimming, case folding and a space (R1, R2)", () => {
    expect(passport.isValid("CS265436")).toBe(true);
    expect(passport.isValid("fh123456")).toBe(true);
    expect(passport.isValid("FH 123456")).toBe(true);
    expect(passport.isValid(" OO000000 ")).toBe(true);
  });

  it("rejects a wrong length, a wrong order, a hyphen and non-ASCII letters, without raising", () => {
    expect(passport.isValid("FH12345")).toBe(false);
    expect(passport.isValid("FH1234567")).toBe(false);
    expect(passport.isValid("F1234567")).toBe(false);
    expect(passport.isValid("1H123456")).toBe(false);
    expect(passport.isValid("-FH123456")).toBe(false);
    expect(passport.isValid("AB-123456")).toBe(false);
    expect(passport.isValid("ÉH123456")).toBe(false);
    expect(passport.isValid("")).toBe(false);
    expect(passport.isValid("a".repeat(257))).toBe(false);
    expect(passport.isValid(`FH123456${" ".repeat(248)}`)).toBe(true);
    expect(passport.isValid(`FH123456${" ".repeat(249)}`)).toBe(false);
    expect(passport.isValid(123_456_789 as unknown as string)).toBe(false);
  });

  it("formats and parses to the 8-character canonical form (R5)", () => {
    expect(passport.format("fh123456")).toBe("FH123456");
    expect(passport.parse("AB 123456")).toBe("AB123456");
  });

  it("raises invalid_input for a value of the wrong shape, naming the function and rule", () => {
    expect(thrown(() => passport.format("FH12345"))).toMatchObject({
      kind: "invalid_input",
      function: "passport.format",
      rule: "passport.R1",
    });
    expect(thrown(() => passport.parse("FH12345A"))).toMatchObject({ rule: "passport.R1" });
    expect(thrown(() => passport.parse(123_456_789 as unknown as string))).toMatchObject({
      rule: "passport.R1",
    });
    expect(thrown(() => passport.parse("1H123456"))).toMatchObject({
      kind: "invalid_input",
      function: "passport.parse",
      rule: "passport.R2",
    });
    expect(thrown(() => passport.parse("ÉH123456"))).toMatchObject({
      kind: "invalid_input",
      rule: "passport.R2",
    });
    expect(thrown(() => passport.parse("FH-12345"))).toMatchObject({
      kind: "invalid_input",
      rule: "passport.R1",
    });
    expect(thrown(() => passport.parse("AB-123456"))).toMatchObject({ rule: "passport.R1" });
    expect(thrown(() => passport.parse("A-123456"))).toMatchObject({ rule: "passport.R2" });
    expect(thrown(() => passport.parse("F\n123456"))).toMatchObject({ rule: "passport.R2" });
    expect(thrown(() => passport.parse("1H 123456"))).toMatchObject({ rule: "passport.R2" });
    expect(thrown(() => passport.format(""))).toMatchObject({ kind: "invalid_input" });
  });

  it("generates two letters and six digits that always pass isValid (test data only)", () => {
    for (let i = 0; i < 50; i += 1) {
      const value = passport.generate();
      expect(value).toMatch(SHAPE);
      expect(passport.isValid(value)).toBe(true);
    }
    // Property cases are skipped by the conformance test, so cover the registry entry here.
    expect(respond(JSON.stringify({ fn: "passport.generate" }))).toEqual({
      returns: expect.stringMatching(SHAPE),
    });
  });
});
