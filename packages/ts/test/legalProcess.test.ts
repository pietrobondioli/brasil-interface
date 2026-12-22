import { describe, expect, it } from "vitest";
import { legalProcess } from "../src/index.js";

const PLAIN = /^\d{20}$/u;
const MASKED = /^\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}$/u;

describe("legalProcess", () => {
  it("answers false for a value that is not a string", () => {
    expect(legalProcess.isValid(12 as unknown as string)).toBe(false);
  });

  it("accepts the r = 0 and r = 1 alternative check digits (R5)", () => {
    expect(legalProcess.isValid("0000073-01.2025.8.26.0000")).toBe(true);
    expect(legalProcess.isValid("0000086-00.2025.8.26.0000")).toBe(true);
    expect(legalProcess.isValid("0000060-99.2025.8.26.0000")).toBe(true);
  });

  it("generates numbers that pass isValid, in both forms", () => {
    for (let i = 0; i < 100; i += 1) {
      const plain = legalProcess.generate();
      expect(plain).toMatch(PLAIN);
      expect(legalProcess.isValid(plain)).toBe(true);
      expect(legalProcess.generate({ formatted: true })).toMatch(MASKED);
    }
  });
});
