import { describe, expect, it } from "vitest";
import { currency } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("currency.convertToWords, the link before the last class", () => {
  it('writes no "e" before a class that is not the last (currency.R11)', () => {
    // 1.050.001: "um milhão", then "cinquenta mil" (not last, so a space), then "e um" (last, below 100).
    expect(currency.convertToWords("1050001")).toBe("um milhão cinquenta mil e um reais");
  });
});

describe("currency.parse, the rule each shape breaks", () => {
  it("names R21 for a value with thousands dots but a wrong group (currency.R21)", () => {
    expect(thrown(() => currency.parse("1.23,45"))).toMatchObject({
      kind: "invalid_input",
      rule: "currency.R21",
    });
    expect(thrown(() => currency.parse("12.34,56"))).toMatchObject({ rule: "currency.R21" });
  });

  it("names R20 for any other text that is not the display form (currency.R20)", () => {
    for (const value of ["x1,00", "1,0", "1,000", "1,ab", "abc"]) {
      expect(thrown(() => currency.parse(value))).toMatchObject({
        kind: "invalid_input",
        rule: "currency.R20",
      });
    }
    expect(thrown(() => currency.parse(123 as unknown as string))).toMatchObject({
      kind: "invalid_input",
    });
  });

  it("names R23 for a value with a minus sign (currency.R23)", () => {
    expect(thrown(() => currency.parse("-1,00"))).toMatchObject({ rule: "currency.R23" });
  });
});
