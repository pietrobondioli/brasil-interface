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

  it("parses to the canonical 20 digits without checking the check digits", () => {
    expect(legalProcess.parse("7244320-69.2025.1.00.0000")).toBe("72443206920251000000");
    expect(legalProcess.parse("7244320-00.2025.1.00.0000")).toBe("72443200020251000000");
    expect(legalProcess.parse("8676168-34.2008.9.21.0000")).toBe("86761683420089210000");
  });

  it("splits a valid number into its parts, leading zeros kept", () => {
    expect(legalProcess.getInfo("7244320-69.2025.1.00.0000")).toEqual({
      sequence: "7244320",
      checkDigits: "69",
      year: "2025",
      branch: "1",
      court: "00",
      unit: "0000",
    });
    expect(legalProcess.getInfo("8676168-34.2008.9.21.0000").sequence).toBe("8676168");
  });

  it("raises invalid_check_digit when mod 97 fails, and invalid_input first for the shape", () => {
    expect(thrown(() => legalProcess.getInfo("7244320-00.2025.1.00.0000"))).toMatchObject({
      kind: "invalid_check_digit",
      rule: "legalProcess.R4",
    });
    expect(thrown(() => legalProcess.getInfo("7244320-00.2025.1.00.000"))).toMatchObject({
      kind: "invalid_input",
      rule: "legalProcess.R1",
    });
  });

  it("names legalProcess.generate in an option error", () => {
    expect(thrown(() => legalProcess.generate({ obfusc: true } as never))).toMatchObject({
      kind: "invalid_argument",
      function: "legalProcess.generate",
    });
  });
});
