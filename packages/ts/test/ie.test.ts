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

describe("ie.generate", () => {
  it("gives a valid SP registration for every draw", () => {
    for (let i = 0; i < 2000; i += 1) {
      const plain = ie.generate("SP");
      expect(plain).toMatch(PLAIN);
      expect(ie.isValid(plain, "SP")).toBe(true);
      const masked = ie.generate("SP", { formatted: true });
      expect(masked).toMatch(MASKED);
      expect(ie.isValid(masked, "SP")).toBe(true);
    }
  });

  it("raises unsupported for every UF whose rules are on hold", () => {
    for (const uf of UFS_ON_HOLD) {
      expect(thrown(() => ie.generate(uf))).toMatchObject({ kind: "unsupported", rule: "ie.R1" });
    }
  });

  it("raises invalid_argument for a UF that is not one of the 27, and for a bad option", () => {
    expect(thrown(() => ie.generate("XX"))).toMatchObject({
      kind: "invalid_argument",
      field: "uf",
    });
    expect(
      thrown(() => ie.generate("MG", { formatted: "yes" as unknown as boolean })),
    ).toMatchObject({
      kind: "invalid_argument",
    });
  });
});
