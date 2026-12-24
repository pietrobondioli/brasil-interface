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
