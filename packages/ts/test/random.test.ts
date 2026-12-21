// Paths that depend on the random source: rejection sampling and the all-same retry.
import { afterEach, describe, expect, it, vi } from "vitest";
import { randomIndex } from "../src/digits.js";
import { cnh, cpf } from "../src/index.js";

/** The next getRandomValues calls each write one of `draws`, then the real source resumes. */
function feed(draws: number[]): void {
  const spy = vi.spyOn(crypto, "getRandomValues");
  for (const d of draws) {
    spy.mockImplementationOnce(<T extends ArrayBufferView | null>(a: T): T => {
      new Uint32Array((a as unknown as Uint32Array).buffer)[0] = d;
      return a;
    });
  }
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe("random source", () => {
  it("redraws above the largest multiple of n, so there is no modulo bias", () => {
    feed([0xff_ff_ff_ff, 7]);
    expect(randomIndex(10)).toBe(7);
  });

  it("cpf.generate and cnh.generate never return an all-same number", () => {
    feed(new Array<number>(9).fill(0));
    const c = cpf.generate();
    expect(c).not.toBe("00000000000");
    expect(cpf.isValid(c)).toBe(true);
    feed(new Array<number>(9).fill(0));
    const h = cnh.generate();
    expect(h).not.toBe("00000000000");
    expect(cnh.isValid(h)).toBe(true);
  });
});
