import { describe, expect, it, vi } from "vitest";
import { pis } from "../src/index.js";
import { thrown } from "./helpers.js";

const MASKED = /^\d{3}\.\d{5}\.\d{2}-\d$/u;

describe("pis", () => {
  it("accepts a valid number and rejects 00000000000", () => {
    expect(pis.isValid("120.12345.67-2")).toBe(true);
    expect(pis.isValid("12012345672")).toBe(true);
    expect(pis.isValid("00000000000")).toBe(false);
  });

  it("formats with the PIS mask", () => {
    expect(pis.format("12012345672")).toBe("120.12345.67-2");
  });

  it("generates values that pass isValid, never 00000000000", () => {
    for (let i = 0; i < 50; i += 1) {
      expect(pis.isValid(pis.generate())).toBe(true);
    }
    expect(pis.generate({ formatted: true })).toMatch(MASKED);
  });
});

describe("pis.generate", () => {
  it("never returns 00000000000, even when its first random draw is all zeros (R6)", () => {
    const real = crypto.getRandomValues.bind(crypto);
    let draws = 0;
    const spy = vi.spyOn(crypto, "getRandomValues").mockImplementation((array) => {
      draws += 1;
      if (draws <= 10) {
        (array as Uint32Array).fill(0);
        return array;
      }
      return real(array);
    });
    try {
      const value = pis.generate();
      expect(value).not.toBe("00000000000");
      expect(pis.isValid(value)).toBe(true);
    } finally {
      spy.mockRestore();
    }
  });

  it("names pis.generate in an option error", () => {
    expect(thrown(() => pis.generate({ formatted: "yes" } as never))).toMatchObject({
      kind: "invalid_argument",
      function: "pis.generate",
    });
    expect(thrown(() => pis.generate({ obfusc: true } as never))).toMatchObject({
      function: "pis.generate",
    });
  });
});
