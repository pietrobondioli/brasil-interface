// What the spec cases leave out for the pilot domains: TypeScript-only values and rare branches.
import { describe, expect, it } from "vitest";
import { boleto, currency, date, ie, municipality, pixCode } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("a long run of spaces inside a value", () => {
  // Quadratic time would take minutes here, past the test timeout.
  it("is read in linear time", () => {
    const value = `x${" ".repeat(500_000)}x`;
    expect(pixCode.isValid(value)).toBe(false);
    expect(thrown(() => municipality.getCodeByName("x", value))).toMatchObject({ field: "uf" });
  });
});

describe("options", () => {
  it("refuses a null uf or asOf, and takes undefined as absent", () => {
    const line = "00190500954014481606906809350314337370000000100";
    const calls = {
      uf: () => date.isHoliday("2026-12-25", { uf: null as never }),
      asOf: () => boleto.getInfo(line, { asOf: null as never }),
    };
    for (const [field, call] of Object.entries(calls)) {
      expect(thrown(call)).toMatchObject({ kind: "invalid_argument", field });
    }
    expect(date.isHoliday("2026-12-25", {})).toBe(true);
    expect(boleto.getInfo(line, {})).toEqual(boleto.getInfo(line));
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

describe("pixCode.build", () => {
  it.each([null, "x", 1, [], [{}]])("refuses %o as the input", (input) => {
    expect(thrown(() => pixCode.build(input as never))).toMatchObject({
      kind: "invalid_argument",
      function: "pixCode.build",
      field: "fields",
    });
  });
});

/** A static code with some fields replaced, added, or left out (null), and a right CRC. */
function payload(changes: Record<string, string | null> = {}): string {
  const fields = {
    "00": "01",
    "26": "0014br.gov.bcb.pix0107a@b.com",
    "52": "0000",
    "53": "986",
    "58": "BR",
    "59": "FULANO",
    "60": "SAO PAULO",
    "62": "0503***",
    ...changes,
  };
  const body = Object.entries(fields)
    .sort(([a], [b]) => (a < b ? -1 : 1))
    .map(([id, v]) => (v === null ? "" : `${id}${String(v.length).padStart(2, "0")}${v}`))
    .join("");
  let crc = 0xff_ff;
  for (const byte of new TextEncoder().encode(`${body}6304`)) {
    crc ^= byte * 256;
    for (let i = 0; i < 8; i += 1) {
      crc = (crc * 2) ^ (crc >= 0x80_00 ? 0x1_10_21 : 0);
    }
  }
  return `${body}6304${crc.toString(16).toUpperCase().padStart(4, "0")}`;
}

describe("pixCode fields", () => {
  it("accepts the base payload", () => {
    expect(pixCode.isValid(payload())).toBe(true);
  });

  it.each([
    ["00", "001"],
    ["00", "011"],
    ["01", "123"],
    ["26", "0107a@b.com"],
    ["26", `0014br.gov.bcb.pix0178${"a".repeat(78)}`],
    ["26", `0014br.gov.bcb.pix0107a@b.com0273${"a".repeat(73)}`],
    ["26", `0014br.gov.bcb.pix2578${"a".repeat(78)}`],
    ["52", "00000"],
    ["53", "9860"],
    ["53", "0986"],
    ["54", "12345678901.12"],
    ["58", "BRA"],
    ["58", "ABR"],
    ["59", "A".repeat(26)],
    ["60", "A".repeat(16)],
  ])("refuses field %s as %s", (id, value) => {
    expect(pixCode.isValid(payload({ [id]: value }))).toBe(false);
  });
});

describe("date", () => {
  // Good Friday, two days before the Easter of published tables, over several centuries.
  it.each([
    "1818-03-20",
    "1886-04-23",
    "1943-04-23",
    "1954-04-16",
    "1981-04-17",
    "2008-03-21",
    "2016-03-25",
    "2038-04-23",
    "2049-04-16",
    "2076-04-17",
    "2100-03-26",
    "2285-03-20",
  ])("finds Good Friday on %s", (day) => {
    const names = date.getHolidays(Number(day.slice(0, 4))).filter((h) => h.date === day);
    expect(names).toHaveLength(1);
    expect(date.isHoliday(day)).toBe(true);
  });

  it("takes every year from 1 to 9999", () => {
    expect(date.getHolidays(1).length).toBeGreaterThan(0);
    expect(date.getHolidays(9999).length).toBeGreaterThan(0);
  });
});

describe("municipality.getCodeByName", () => {
  it.each([
    ["ÁGUA BOA", "MT", "5100201"],
    ["agua boa", "MT", "5100201"],
    ["VITÓRIA DA CONQUISTA", "BA", "2933307"],
    ["florianopolis", "SC", "4205407"],
    ["mogi guacu", "SP", "3530706"],
    ["GOIÂNIA", "GO", "5208707"],
  ])("folds %s", (name, uf, code) => {
    expect(municipality.getCodeByName(name, uf)).toBe(code);
  });
});

describe("currency", () => {
  it("separates every group of thousands, and only those", () => {
    expect(currency.format("1234567890.12").replace("\u00a0", " ")).toBe("R$ 1.234.567.890,12");
  });

  it("joins a round hundred and a small rest with e", () => {
    expect(currency.convertToWords("1100.00")).toBe("mil e cem reais");
    expect(currency.convertToWords("1120.00")).toBe("mil cento e vinte reais");
  });
});
