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

  it("returns the UF of issue, Exterior for code 28", () => {
    expect(voterId.getInfo("102345670388")).toEqual({ uf: "RJ" });
    expect(voterId.getInfo("102345672887")).toEqual({ uf: "Exterior" });
  });

  it("generates numbers that pass strict mode, and format is unsupported", () => {
    for (let i = 0; i < 50; i++) {
      expect(voterId.isValid(voterId.generate(), { mode: "strict" })).toBe(true);
    }
    expect(thrown(() => voterId.format("102345670388"))).toMatchObject({ kind: "unsupported" });
  });
});
