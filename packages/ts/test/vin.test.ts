import { describe, expect, it } from "vitest";
import { vin } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("vin", () => {
  it("accepts a VIN in permissive mode, which is the default", () => {
    expect(vin.isValid("5GZCZ43D13S812715")).toBe(true);
    expect(vin.isValid("5GZCZ43D13S812715", { mode: "permissive" })).toBe(true);
    expect(vin.isValid("SGZCZ43D13S812715", { mode: "permissive" })).toBe(true);
  });

  it("checks the 9th-position check digit only in strict mode", () => {
    expect(vin.isValid("1M8GDM9AXKP042788", { mode: "strict" })).toBe(true);
    expect(vin.isValid("1M8GDM9A0KP042788")).toBe(true);
    expect(vin.isValid("1M8GDM9A0KP042788", { mode: "strict" })).toBe(false);
  });

  it("normalises case and spaces, and rejects I, O, Q and U in position 10", () => {
    expect(vin.isValid("1m8gdm9axkp042788", { mode: "strict" })).toBe(true);
    expect(vin.isValid("1M8GDM9AXKP04278")).toBe(false);
    expect(vin.isValid("1M8GDM9AIKP042788")).toBe(false);
    expect(vin.isValid("1M8GDM9AXUP042788")).toBe(false);
  });

  it("throws invalid_argument for an unknown mode", () => {
    expect(
      thrown(() => vin.isValid("1M8GDM9AXKP042788", { mode: "loose" as never })),
    ).toMatchObject({ kind: "invalid_argument", function: "vin.isValid" });
  });

  it("reads each letter's value in the strict check digit (vin.R8, R7)", () => {
    // Each of these letters takes its value from the transliteration table (R8): B E F H J L N R T U V W Y.
    expect(vin.isValid("BEFHJLNR8TUVWY123", { mode: "strict" })).toBe(true);
    expect(vin.isValid("BEFHJLNR8TUVWY123")).toBe(true);
  });

  it("keeps the 17 characters whole: no extra character before or after (vin.R1)", () => {
    expect(vin.isValid("9BEFHJLNR8TUVWY123")).toBe(false);
    expect(vin.isValid("BEFHJLNR8TUVWY1239")).toBe(false);
  });
});

describe("vin.isValid, options", () => {
  it("names the function in an option error", () => {
    expect(thrown(() => vin.isValid("1HGCM82633A004352", { x: 1 } as never))).toMatchObject({
      kind: "invalid_argument",
      function: "vin.isValid",
    });
  });
});
