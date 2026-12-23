import { describe, expect, it } from "vitest";
import { cstIbsCbs } from "../src/index.js";

describe("cstIbsCbs", () => {
  it("accepts the three digits of a code, with spaces at any place and at the ends", () => {
    expect(cstIbsCbs.isValid("830")).toBe(true);
    expect(cstIbsCbs.isValid(" 410 ")).toBe(true);
    expect(cstIbsCbs.isValid("4 10")).toBe(true);
  });

  it("rejects a code that is not on the page, a wrong length and a letter O", () => {
    expect(cstIbsCbs.isValid("001")).toBe(false);
    expect(cstIbsCbs.isValid("00")).toBe(false);
    expect(cstIbsCbs.isValid("0000")).toBe(false);
    expect(cstIbsCbs.isValid("41O")).toBe(false);
    expect(cstIbsCbs.isValid("")).toBe(false);
    expect(cstIbsCbs.isValid(null as unknown as string)).toBe(false);
  });

  it("returns the record of a code, and null for an unknown one", () => {
    expect(cstIbsCbs.get("410")).toEqual({
      code: "410",
      description: "Imunidade e não incidência",
      validFrom: "2025-05-01",
      validUntil: null,
    });
    expect(cstIbsCbs.get("550")).toMatchObject({ description: "Suspensão" });
    expect(cstIbsCbs.get("001")).toBeNull();
    expect(cstIbsCbs.get(null as unknown as string)).toBeNull();
  });
});
