import { describe, expect, it } from "vitest";
import { ie } from "../src/index.js";
import { thrown } from "./helpers.js";

const PLAIN = /^\d{12}$/u;
const MASKED = /^\d{3}\.\d{3}\.\d{3}\.\d{3}$/u;
const UFS_ON_HOLD = [
  "AC",
  "AL",
  "AP",
  "AM",
  "BA",
  "CE",
  "DF",
  "ES",
  "GO",
  "MA",
  "MT",
  "MS",
  "MG",
  "PA",
  "PB",
  "PR",
  "PE",
  "PI",
  "RJ",
  "RN",
  "RS",
  "RO",
  "RR",
  "SC",
  "SE",
  "TO",
];

describe("ie.isValid", () => {
  it("refuses a registration whose first check digit is wrong even when the second is right", () => {
    // 110042491003: the 9th digit should be 0 (R3); the 12th is right for the first 11 (R4).
    expect(ie.isValid("110042491003", "SP")).toBe(false);
  });

  it("names the function in an option error", () => {
    expect(thrown(() => ie.isValid("110042490000", "SP", { x: 1 } as never))).toMatchObject({
      kind: "invalid_argument",
      function: "ie.isValid",
    });
  });
});

describe("ie.generate", () => {
  it("names the function in an option error", () => {
    expect(thrown(() => ie.generate({ x: 1 } as never))).toMatchObject({
      kind: "invalid_argument",
      function: "ie.generate",
    });
  });

  it("gives a valid SP registration for every draw", () => {
    for (let i = 0; i < 2000; i += 1) {
      const plain = ie.generate({ uf: "SP" });
      expect(plain).toMatch(PLAIN);
      expect(ie.isValid(plain, "SP")).toBe(true);
      const masked = ie.generate({ uf: "SP", formatted: true });
      expect(masked).toMatch(MASKED);
      expect(ie.isValid(masked, "SP")).toBe(true);
    }
  });

  it("draws a supported UF when uf is absent", () => {
    for (let i = 0; i < 200; i += 1) {
      expect(ie.isValid(ie.generate(), "SP")).toBe(true);
    }
  });

  it("varies: 2000 draws give almost all different values", () => {
    const values = new Set<string>();
    for (let i = 0; i < 2000; i += 1) {
      values.add(ie.generate({ uf: "SP" }));
    }
    expect(values.size).toBeGreaterThan(1990);
  });

  it("raises unsupported for every UF whose rules are on hold", () => {
    for (const uf of UFS_ON_HOLD) {
      expect(thrown(() => ie.generate({ uf }))).toMatchObject({
        kind: "unsupported",
        rule: "ie.R1",
      });
    }
  });

  it("raises invalid_argument for a UF that is not one of the 27, and for a bad option", () => {
    expect(thrown(() => ie.generate({ uf: "XX" }))).toMatchObject({
      kind: "invalid_argument",
      field: "uf",
    });
    expect(thrown(() => ie.generate({ uf: 5 as unknown as string }))).toMatchObject({
      kind: "invalid_argument",
      field: "uf",
    });
    expect(
      thrown(() => ie.generate({ uf: "MG", formatted: "yes" as unknown as boolean })),
    ).toMatchObject({
      kind: "invalid_argument",
    });
  });
});
