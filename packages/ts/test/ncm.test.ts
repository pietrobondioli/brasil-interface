import { describe, expect, it } from "vitest";
import { ncm } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("ncm", () => {
  it("accepts an item with its dots, without them, and with dots or spaces anywhere", () => {
    expect(ncm.isValid("0101.21.00")).toBe(true);
    expect(ncm.isValid("01012100")).toBe(true);
    expect(ncm.isValid("0101 21 00")).toBe(true);
    expect(ncm.isValid("0101 .21.00")).toBe(true);
    expect(ncm.isValid(" 9706.90.00 ")).toBe(true);
  });

  it("rejects a heading, a subheading, a subdivision, an unknown item and a letter", () => {
    expect(ncm.isValid("0101.2")).toBe(false);
    expect(ncm.isValid("0101.21")).toBe(false);
    expect(ncm.isValid("0102.29.1")).toBe(false);
    expect(ncm.isValid("0101.21.01")).toBe(false);
    expect(ncm.isValid("0101.21.00 Ex 01")).toBe(false);
    expect(ncm.isValid("0101.21.0A")).toBe(false);
    expect(ncm.isValid("")).toBe(false);
    expect(ncm.isValid(null as unknown as string)).toBe(false);
  });

  it("refuses a dot outside the printed places, as R3 (DEC-244)", () => {
    expect(ncm.isValid("01.01.21.00")).toBe(false);
    expect(ncm.isValid("0101.2100")).toBe(false);
    expect(thrown(() => ncm.format("01.01.21.00"))).toMatchObject({
      kind: "invalid_input",
      rule: "ncm.R3",
    });
    expect(thrown(() => ncm.parse("0101.2100"))).toMatchObject({
      kind: "invalid_input",
      rule: "ncm.R3",
    });
  });

  it("formats an item as NNNN.NN.NN and parses it to eight digits", () => {
    expect(ncm.format("01012100")).toBe("0101.21.00");
    expect(ncm.format("0101.21.01")).toBe("0101.21.01");
    expect(ncm.parse("0101.21.00")).toBe("01012100");
    expect(ncm.parse(" 0101 21 00 ")).toBe("01012100");
  });

  it("raises invalid_input with R1 for a value of the wrong shape", () => {
    expect(thrown(() => ncm.format("0101.21"))).toMatchObject({
      kind: "invalid_input",
      rule: "ncm.R1",
    });
    expect(thrown(() => ncm.parse("0101-21.00"))).toMatchObject({
      kind: "invalid_input",
      rule: "ncm.R1",
    });
    expect(thrown(() => ncm.parse(null as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "ncm.R1",
    });
  });
});
