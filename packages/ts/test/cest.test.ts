import { describe, expect, it } from "vitest";
import { cest } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("cest", () => {
  it("formats 7 digits as SS.III.SS, with or without separators, without checking the segment list", () => {
    expect(cest.format("0100100")).toBe("01.001.00");
    expect(cest.format(" 01 001 00 ")).toBe("01.001.00");
    expect(cest.format("99.999.99")).toBe("99.999.99");
  });

  it("names R1 for a wrong length or a letter, and R3 for another symbol", () => {
    expect(thrown(() => cest.format("01.001.0"))).toMatchObject({
      kind: "invalid_input",
      rule: "cest.R1",
    });
    expect(thrown(() => cest.format("01.001.0A"))).toMatchObject({
      kind: "invalid_input",
      rule: "cest.R1",
    });
    expect(thrown(() => cest.format("01/001/00"))).toMatchObject({
      kind: "invalid_input",
      rule: "cest.R3",
    });
    expect(thrown(() => cest.format(""))).toMatchObject({ kind: "invalid_input", rule: "cest.R1" });
    expect(thrown(() => cest.format(null as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "cest.R1",
    });
  });

  it("returns the 7-digit canonical form", () => {
    expect(cest.parse("01.001.00")).toBe("0100100");
    expect(cest.parse("0100100")).toBe("0100100");
    expect(cest.parse("27.000.00")).toBe("2700000");
    expect(thrown(() => cest.parse("01.001.0"))).toMatchObject({
      kind: "invalid_input",
      rule: "cest.R1",
    });
  });
});
