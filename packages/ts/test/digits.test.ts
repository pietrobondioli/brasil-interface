import { describe, expect, it, vi } from "vitest";
import { randomIndex } from "../src/digits.js";

describe("randomIndex, without modulo bias (C-NULL-2 is not involved)", () => {
  it("rejects a draw at the limit, so 2^32 - 1 gives no extra 0 for n = 3", () => {
    // For n = 3 the limit is 2^32 - 1: that draw is rejected, the next draw (1) gives index 1.
    const draws = [4_294_967_295, 1];
    const spy = vi.spyOn(crypto, "getRandomValues").mockImplementation((array) => {
      (array as Uint32Array)[0] = draws.shift() ?? 0;
      return array;
    });
    try {
      expect(randomIndex(3)).toBe(1);
      expect(draws).toEqual([]);
    } finally {
      spy.mockRestore();
    }
  });
});
