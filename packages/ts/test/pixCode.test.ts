import { describe, expect, it } from "vitest";
import type { BrasilInterfaceError } from "../src/errors.js";
import { build, getInfo } from "../src/domains/pixCode.js";

/** The field of a payload: ID, two-digit length, value. */
function tlv(id: string, value: string): string {
  return `${id}${String(value.length).padStart(2, "0")}${value}`;
}

/** CRC-16/CCITT-FALSE, as the spec gives it (R9). */
function crc16(body: string): string {
  let crc = 0xff_ff;
  for (const c of body) {
    crc ^= c.charCodeAt(0) << 8;
    for (let bit = 0; bit < 8; bit += 1) {
      crc = (crc << 1) ^ (crc >= 0x80_00 ? 0x1_10_21 : 0);
    }
  }
  return crc.toString(16).toUpperCase().padStart(4, "0");
}

type Field = readonly [string, string];

/** The fields as text, in order. */
function text(fields: readonly Field[]): string {
  return fields.map(([id, value]) => tlv(id, value)).join("");
}

/** A payload with a correct CRC: the fields, then field 63 with the CRC of all that came before. */
function sealed(fields: readonly Field[]): string {
  const body = `${text(fields)}6304`;
  return body + crc16(body);
}

const PIX_TEMPLATE: readonly Field[] = [
  ["00", "br.gov.bcb.pix"],
  ["01", "pix@example.com"],
];
const BASE: readonly Field[] = [
  ["00", "01"],
  ["26", text(PIX_TEMPLATE)],
  ["52", "0000"],
  ["53", "986"],
  ["58", "BR"],
  ["59", "NAME"],
  ["60", "CITY"],
  ["62", tlv("05", "***")],
];

/** The kind and rule of the error a payload gives, or "ok" when it reads. */
function refusal(value: string): { kind: string; rule: string | null } | "ok" {
  try {
    getInfo(value);
    return "ok";
  } catch (error) {
    const { kind, rule } = error as BrasilInterfaceError;
    return { kind, rule };
  }
}

/** The kind, field and rule of the error `build` gives for these fields. */
function buildRefusal(
  overrides: Partial<Parameters<typeof build>[0]>,
): { kind: string; field: string | null; rule: string | null } | "ok" {
  const fields = {
    pixKey: "pix@example.com",
    merchantName: "NAME",
    merchantCity: "CITY",
    ...overrides,
  };
  try {
    build(fields);
    return "ok";
  } catch (error) {
    const { kind, field, rule } = error as BrasilInterfaceError;
    return { kind, field, rule };
  }
}

describe("a valid Pix BR Code reads", () => {
  it("reads a payload built with a correct CRC", () => {
    expect(refusal(sealed(BASE))).toBe("ok");
  });

  it("refuses a payload with no field 00 as R7, not R6", () => {
    expect(refusal(sealed(BASE.slice(1)))).toEqual({ kind: "invalid_input", rule: "pixCode.R7" });
  });

  it("refuses a payload of 513 characters as R1", () => {
    expect(refusal("A".repeat(513))).toEqual({ kind: "invalid_input", rule: "pixCode.R1" });
  });

  it("refuses a payload that does not parse as fields, as R3", () => {
    expect(refusal("0")).toEqual({ kind: "invalid_input", rule: "pixCode.R3" });
  });

  it("refuses a template that does not parse as fields, as R4", () => {
    expect(refusal(sealed([...BASE.slice(0, 1), ["26", "00"], ...BASE.slice(2)]))).toEqual({
      kind: "invalid_input",
      rule: "pixCode.R4",
    });
  });
});

describe("the CRC field of a payload (R9, R10)", () => {
  it.each(["ABC", "ABCDE", "12ABCD", "ABCD12", "GHIJ"])(
    "refuses the CRC %s, which is not four hex digits, as R9",
    (crc) => {
      expect(refusal(`${text(BASE)}${tlv("63", crc)}`)).toEqual({
        kind: "invalid_input",
        rule: "pixCode.R9",
      });
    },
  );

  it("refuses a CRC in lower case as R10", () => {
    expect(refusal(`${text(BASE)}${tlv("63", "abcd")}`)).toEqual({
      kind: "invalid_input",
      rule: "pixCode.R10",
    });
  });
});

describe("the root fields (R18, R26, R27)", () => {
  it("refuses an empty field 61 as R26", () => {
    expect(refusal(sealed([...BASE, ["61", ""]]))).toEqual({
      kind: "invalid_input",
      rule: "pixCode.R26",
    });
  });

  it("refuses a field 01 that is not two characters as R27", () => {
    expect(refusal(sealed([...BASE, ["01", "1"]]))).toEqual({
      kind: "invalid_input",
      rule: "pixCode.R27",
    });
  });

  it("gives the additional data of 29 characters, and refuses 30 as R18", () => {
    const at29: Field[] = [
      ...BASE.slice(0, 7),
      ["62", tlv("05", "***") + tlv("99", "x".repeat(18))],
    ];
    const at30: Field[] = [
      ...BASE.slice(0, 7),
      ["62", tlv("05", "***") + tlv("99", "x".repeat(19))],
    ];
    expect(refusal(sealed(at29))).toBe("ok");
    expect(refusal(sealed(at30))).toEqual({ kind: "invalid_input", rule: "pixCode.R18" });
  });
});

describe("the fields of build (R2, R15, R20, R21, R22, R24, R25, R33)", () => {
  it.each([
    ["merchantName", "A\tB", "pixCode.R2"],
    ["merchantCity", "A\tB", "pixCode.R2"],
    ["description", "A\tB", "pixCode.R2"],
    ["description", "d".repeat(73), "pixCode.R15"],
    ["txid", "*", "pixCode.R20"],
  ])("refuses %s %o as %s", (field, value, rule) => {
    expect(buildRefusal({ [field]: value })).toEqual({
      kind: "invalid_argument",
      field,
      rule,
    });
  });

  it.each([
    ["12.345", "pixCode.R22"],
    ["-12.345", "pixCode.R22"],
    ["+12", "pixCode.R22"],
    ["+1.5", "pixCode.R22"],
    ["-1234567890.1", "pixCode.R22"],
    ["12345678901234.5", "pixCode.R21"],
    ["abc", "pixCode.R21"],
    ["a12", "pixCode.R21"],
    ["1.x", "pixCode.R21"],
    ["12.345x", "pixCode.R21"],
  ])("refuses the amount %s as %s", (amount, rule) => {
    expect(buildRefusal({ amount })).toEqual({ kind: "invalid_argument", field: "amount", rule });
  });

  it("takes an amount of 12.34", () => {
    expect(buildRefusal({ amount: "12.34" })).toBe("ok");
  });
});
