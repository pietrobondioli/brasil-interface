import { describe, expect, it } from "vitest";
import { voterId } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("voterId", () => {
  it("accepts a valid number and rejects an unknown UF code", () => {
    expect(voterId.isValid("102345670388")).toBe(true);
    expect(voterId.isValid("102345670388", { mode: "strict" })).toBe(true);
    expect(voterId.isValid("102345672984")).toBe(false);
  });

  it("rejects an unknown mode with invalid_argument, even for a bad value", () => {
    expect(thrown(() => voterId.isValid("garbage", { mode: "loose" as never }))).toMatchObject({
      kind: "invalid_argument",
      function: "voterId.isValid",
    });
  });

  it("rejects a misspelt option name with invalid_argument (C-OPT-1)", () => {
    expect(thrown(() => voterId.isValid("102345670388", { mod: "strict" } as never))).toMatchObject(
      {
        kind: "invalid_argument",
        function: "voterId.isValid",
      },
    );
  });

  it("gives the UF of issue, and refuses an unknown UF code or wrong check digits", () => {
    expect(voterId.getInfo("102345670388")).toEqual({ uf: "RJ" });
    expect(voterId.getInfo("102345672887")).toEqual({ uf: "Exterior" });
    expect(thrown(() => voterId.getInfo("100000290000"))).toMatchObject({
      kind: "invalid_input",
      function: "voterId.getInfo",
    });
    expect(thrown(() => voterId.getInfo("102345670389"))).toMatchObject({
      kind: "invalid_check_digit",
      function: "voterId.getInfo",
    });
  });

  it("generates numbers that pass strict mode", () => {
    for (let i = 0; i < 50; i += 1) {
      expect(voterId.isValid(voterId.generate(), { mode: "strict" })).toBe(true);
    }
  });
});

describe("voterId.getInfo check digits", () => {
  it("names a wrong DV1 as voterId.R5", () => {
    expect(thrown(() => voterId.getInfo("102345670379"))).toMatchObject({
      kind: "invalid_check_digit",
      rule: "voterId.R5",
    });
  });
});

describe("voterId, the UF code and the remainder 0 rule", () => {
  it("refuses UF codes 00 and 29 even when their check digits fit (R4)", () => {
    expect(voterId.isValid("123456780094")).toBe(false);
    expect(voterId.isValid("123456782992")).toBe(false);
  });

  it("takes remainder 0 as 0 or 1 in permissive mode only, for UF 01 and 02 (R7)", () => {
    // 10000001 has weighted sum 11 (remainder 0); UF 01, first check digit 0, second 8.
    expect(voterId.isValid("100000010108")).toBe(true);
    expect(voterId.isValid("100000010108", { mode: "strict" })).toBe(false);
    expect(voterId.getInfo("100000010108")).toEqual({ uf: "SP" });
  });

  it("names R2 for 12 characters with a letter, not R1 (the alphabet is digits)", () => {
    expect(thrown(() => voterId.parse("abcdefghijkl"))).toMatchObject({ rule: "voterId.R2" });
  });

  it("names R6 when DV1 is right in permissive mode and DV2 is wrong (remainder 0 case)", () => {
    expect(thrown(() => voterId.getInfo("100000010109"))).toMatchObject({
      kind: "invalid_check_digit",
      rule: "voterId.R6",
    });
  });
});
