import { describe, expect, it } from "vitest";
import { text } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("text", () => {
  it("rejects a lone surrogate as invalid_input (C-NORM-1)", () => {
    for (const value of ["\uD800a", "a\uDC00"]) {
      expect(thrown(() => text.capitalize(value))).toMatchObject({
        kind: "invalid_input",
        function: "text.capitalize",
      });
      expect(thrown(() => text.removeAccents(value))).toMatchObject({ kind: "invalid_input" });
    }
  });

  it("keeps a valid surrogate pair as text", () => {
    expect(text.capitalize("\u{1F600}")).toBe("\u{1F600}");
  });
});
