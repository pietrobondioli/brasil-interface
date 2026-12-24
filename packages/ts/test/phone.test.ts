import { describe, expect, it } from "vitest";
import { BrasilInterfaceError } from "../src/errors.js";
import { phone } from "../src/index.js";
import { thrown } from "./helpers.js";

function ruleOf(fn: () => unknown): string | null {
  return (thrown(fn) as BrasilInterfaceError).rule;
}

describe("phone", () => {
  it("answers false for a value that is not a string, and never throws for it", () => {
    expect(phone.isValid(12 as unknown as string)).toBe(false);
  });

  it("names the failing rule: R2 for a plus sign, R1 for a length, R4 or R5 for the subscriber", () => {
    expect(ruleOf(() => phone.format("+55 11 99999-9999"))).toBe("phone.R2");
    expect(ruleOf(() => phone.format("1133333"))).toBe("phone.R1");
    expect(ruleOf(() => phone.format("11 66666-6666"))).toBe("phone.R4");
    expect(ruleOf(() => phone.format("1199999999"))).toBe("phone.R5");
  });

  it("raises invalid_input for a value that is not a string", () => {
    const e = thrown(() => phone.format(12 as unknown as string)) as BrasilInterfaceError;
    expect(e.kind).toBe("invalid_input");
    expect(e.rule).toBe("phone.R1");
  });

  it("removes +55 and rejects a value that is not a string or is empty after +55", () => {
    expect(phone.removeInternationalDialingCode("+55 (11) 99999-9999")).toBe("(11) 99999-9999");
    expect(
      thrown(() => phone.removeInternationalDialingCode(12 as unknown as string)),
    ).toBeInstanceOf(BrasilInterfaceError);
    expect(thrown(() => phone.removeInternationalDialingCode("+55 "))).toBeInstanceOf(
      BrasilInterfaceError,
    );
  });

  it("draws the DDD at random from the table, and names generate in an option error", () => {
    const ddds = new Set(Array.from({ length: 100 }, () => phone.generate().slice(0, 2)));
    expect(ddds.size).toBeGreaterThan(10);
    expect(thrown(() => phone.generate({ obfusc: true } as never))).toMatchObject({
      kind: "invalid_argument",
      function: "phone.generate",
    });
  });

  it("generates only numbers that pass isValid, in both forms", () => {
    for (let i = 0; i < 100; i += 1) {
      expect(phone.isValid(phone.generate())).toBe(true);
      expect(phone.isValid(phone.generate({ formatted: true }))).toBe(true);
    }
  });

  it("splits the predicates by subscriber length and series, and parse keeps the canonical form", () => {
    expect(phone.isValidLandline("11 3333-3333")).toBe(true);
    expect(phone.isValidLandline("11 99999-9999")).toBe(false);
    expect(phone.isValidMobile("11 99999-9999")).toBe(true);
    expect(phone.isValidMobile("11 3333-3333")).toBe(false);
    expect(phone.isValidService("300 123-4567")).toBe(true);
    expect(phone.isValidService("190")).toBe(false);
    expect(phone.parse("(11) 99999-9999")).toBe("11999999999");
    expect(phone.parse("10 3333-3333")).toBe("1033333333");
  });

  it("names the rule of a parse error the way format does: R2, R1, R4 or R5", () => {
    expect(ruleOf(() => phone.parse("+55 11 99999-9999"))).toBe("phone.R2");
    expect(ruleOf(() => phone.parse("11 9999999"))).toBe("phone.R1");
    expect(ruleOf(() => phone.parse("11 66666-6666"))).toBe("phone.R4");
    expect(ruleOf(() => phone.parse("1199999999"))).toBe("phone.R5");
    expect(ruleOf(() => phone.parse(12 as unknown as string))).toBe("phone.R1");
  });
});
