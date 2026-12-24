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

  it("refuses 8 digits, or 7 digits with a letter after them (R1), so the length is the whole value", () => {
    expect(thrown(() => cest.format("01001000"))).toMatchObject({ rule: "cest.R1" });
    expect(thrown(() => cest.format("0100100A"))).toMatchObject({ rule: "cest.R1" });
    expect(thrown(() => cest.parse("01001000"))).toMatchObject({ rule: "cest.R1" });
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

  it("gets the items in force of a code, in annex and item order, with their NCM lists", () => {
    const info = cest.get("03.010.00");
    expect(info?.cest).toBe("0301000");
    expect(info?.segment).toBe("Cervejas, chopes, refrigerantes, águas e outras bebidas");
    expect(info?.items.map(({ annex, item, ncm }) => [annex, item, ncm])).toEqual([
      ["IV", "10.0", ["2202.10.00", "2202.99.00"]],
      ["XXVII", "9.0", ["2202"]],
      ["XXVII", "10.0", ["2202.10.00", "2202.99.00"]],
    ]);
    expect(cest.get("01.999.00")?.items[0]?.ncm).toEqual([]);
  });

  it("returns new lists on each call, so one result cannot change the next", () => {
    const first = cest.get("03.010.00");
    expect(first?.items).not.toBe(cest.get("03.010.00")?.items);
    expect(first?.items[0]?.ncm).not.toBe(cest.get("03.010.00")?.items[0]?.ncm);
  });

  it("answers null for a bad value, an unknown segment, a code with no item in force", () => {
    expect(cest.get("")).toBeNull();
    expect(cest.get("99.999.99")).toBeNull();
    expect(cest.get("01.110.00")).toBeNull();
    expect(cest.isValid("03.010.00")).toBe(true);
    expect(cest.isValid("01.110.00")).toBe(false);
  });
});
