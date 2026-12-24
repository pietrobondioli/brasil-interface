import { describe, expect, it, vi } from "vitest";
import * as bcbPtax from "../src/domains/bcbPtax.js";

describe("bcbPtax currency text (bcbPtax.R1, C-NORM-8, C-NORM-1)", () => {
  it("refuses text over the 256 code-point cap as invalid_argument, and a lone surrogate as invalid_input, with no request", async () => {
    const request = vi.spyOn(globalThis, "fetch");
    await expect(bcbPtax.getRate(`${"U".repeat(257)}`, "2024-03-15")).rejects.toMatchObject({
      kind: "invalid_argument",
      field: "currency",
    });
    await expect(bcbPtax.getRate("U\ud800S", "2024-03-15")).rejects.toMatchObject({
      kind: "invalid_input",
      field: "currency",
    });
    expect(request).not.toHaveBeenCalled();
    request.mockRestore();
  });
});
