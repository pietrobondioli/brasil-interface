// What the spec cases leave out for the pilot domains: TypeScript-only values and rare branches.
import { describe, expect, it } from "vitest";
import { boleto, currency, date, ie, municipality, pixCode } from "../src/index.js";
import { thrown } from "./helpers.js";

const PIX = { pixKey: "a@b.com", merchantName: "Fulano", merchantCity: "BRASILIA" };

describe("options", () => {
  it("treats a null uf or asOf as absent", () => {
    expect(date.isHoliday("2026-12-25", { uf: null as never })).toBe(true);
    const line = "00190500954014481606906809350314337370000000100";
    expect(boleto.getInfo(line, { asOf: null as never })).toEqual(boleto.getInfo(line));
  });

  it("checks the UF before the value", () => {
    expect(thrown(() => ie.format("garbage", 35 as never))).toMatchObject({
      kind: "invalid_argument",
      function: "ie.format",
    });
    expect(thrown(() => ie.parse("garbage", "MG"))).toMatchObject({
      kind: "unsupported",
      function: "ie.parse",
    });
    // U+017F upper-cases to S, but it is not an ASCII letter.
    expect(thrown(() => municipality.getCodeByName("", "ſp"))).toMatchObject({
      kind: "invalid_argument",
    });
  });
});
