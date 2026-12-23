import { describe, expect, it } from "vitest";
import { bounded, foldedName, trimmed } from "../src/normalise.js";

describe("normalise helpers", () => {
  it("caps identifiers at 256 code points, not UTF-16 units (C-NORM-8)", () => {
    expect(bounded("a".repeat(256))).toHaveLength(256);
    expect(bounded("a".repeat(257))).toBeUndefined();
    // 200 emoji are 400 UTF-16 units but 200 code points: under the cap.
    expect(bounded("😀".repeat(200))).toBe("😀".repeat(200));
    expect(bounded("😀".repeat(257))).toBeUndefined();
  });

  it("trims a region or UF with no cap, and rejects a non-string", () => {
    expect(trimmed(`${" ".repeat(300)}N`)).toBe("N");
    expect(trimmed("a".repeat(300))).toBe("a".repeat(300));
    expect(trimmed(42)).toBeUndefined();
  });

  it("folds a name: trimmed, no accents, lower case", () => {
    expect(foldedName("  Pará  ")).toBe("para");
  });
});
