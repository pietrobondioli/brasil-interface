import { describe, expect, it } from "vitest";
import { legalProcess } from "../src/index.js";
import { thrown } from "./helpers.js";

const PLAIN = /^\d{20}$/u;
const MASKED = /^\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}$/u;

describe("legalProcess", () => {
  it("answers false for a value that is not a string", () => {
    expect(legalProcess.isValid(12 as unknown as string)).toBe(false);
  });

  it("accepts the r = 0 and r = 1 alternative check digits (R5)", () => {
    expect(legalProcess.isValid("1418845-30.2025.8.26.0000")).toBe(true);
    expect(legalProcess.isValid("1688795-45.2025.8.26.0000")).toBe(true);
    expect(legalProcess.isValid("8405798-58.2025.8.26.0000")).toBe(true);
  });

  it("generates numbers that pass isValid, in both forms", () => {
    for (let i = 0; i < 100; i += 1) {
      const plain = legalProcess.generate();
      expect(plain).toMatch(PLAIN);
      expect(legalProcess.isValid(plain)).toBe(true);
      expect(legalProcess.generate({ formatted: true })).toMatch(MASKED);
    }
  });

  it("parses to the canonical 20 digits without checking the check digits", () => {
    expect(legalProcess.parse("8018547-86.2025.1.00.0000")).toBe("80185478620251000000");
    expect(legalProcess.parse("8018547-17.2025.1.00.0000")).toBe("80185471720251000000");
    expect(legalProcess.parse("4455301-72.2008.9.21.0000")).toBe("44553017220089210000");
  });

  it("splits a valid number into its parts, leading zeros kept", () => {
    expect(legalProcess.getInfo("8018547-86.2025.1.00.0000")).toEqual({
      sequence: "8018547",
      checkDigits: "69",
      year: "2025",
      branch: "1",
      court: "00",
      unit: "0000",
    });
    expect(legalProcess.getInfo("4455301-72.2008.9.21.0000").sequence).toBe("0000100");
  });

  it("raises invalid_check_digit when mod 97 fails, and invalid_input first for the shape", () => {
    expect(thrown(() => legalProcess.getInfo("8018547-17.2025.1.00.0000"))).toMatchObject({
      kind: "invalid_check_digit",
      rule: "legalProcess.R4",
    });
    expect(thrown(() => legalProcess.getInfo("8018547-00.2025.1.00.000"))).toMatchObject({
      kind: "invalid_input",
      rule: "legalProcess.R1",
    });
  });
});
