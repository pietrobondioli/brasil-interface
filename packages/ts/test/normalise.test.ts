import { describe, expect, it } from "vitest";
import { bounded, foldedName } from "../src/normalise.js";

const EMOJI = "\u{1F642}";

describe("normalise", () => {
  it("caps a value at 256 code points, not UTF-16 units (C-NORM-8)", () => {
    expect(bounded(EMOJI.repeat(200))).toBe(EMOJI.repeat(200));
    expect(bounded(EMOJI.repeat(256))).toBe(EMOJI.repeat(256));
    expect(bounded(EMOJI.repeat(257))).toBeUndefined();
  });

  it("folds a name to ASCII lower case with no accents (C-NORM-10)", () => {
    expect(foldedName("  Pará  ")).toBe("para");
  });
});
