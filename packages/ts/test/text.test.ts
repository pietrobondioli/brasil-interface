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

  it("names text.R5 and the reason in the message, for a lone surrogate, a non-string and text over 256 code points", () => {
    expect(thrown(() => text.capitalize("a\uDC00"))).toMatchObject({
      rule: "text.R5",
      message: "text.capitalize: value has a lone surrogate",
    });
    expect(thrown(() => text.removeAccents(5 as unknown as string))).toMatchObject({
      rule: "text.R5",
      message: "text.removeAccents: value is not a string",
    });
    expect(thrown(() => text.capitalize("x".repeat(257)))).toMatchObject({
      rule: "text.R5",
      message: "text.capitalize: value is over 256 code points",
    });
  });

  it("counts 256 code points, not UTF-16 units, as the limit", () => {
    expect(text.capitalize("\u{1F600}".repeat(256))).toBe("\u{1F600}".repeat(256));
    expect(thrown(() => text.capitalize("\u{1F600}".repeat(257)))).toMatchObject({
      rule: "text.R5",
    });
  });

  it("keeps a valid surrogate pair as text", () => {
    expect(text.capitalize("\u{1F600}")).toBe("\u{1F600}");
  });
});
