import { describe, expect, it } from "vitest";
import { cbo } from "../src/index.js";
import { BrasilInterfaceError } from "../src/errors.js";
import { cboCbo as rows } from "../src/generated/cboCbo.js";
import { thrown } from "./helpers.js";

const SPACE = " ";

describe("cbo", () => {
  it("accepts six digits or the printed NNNN-NN, with spaces at any place", () => {
    expect(cbo.parse("010105")).toBe("010105");
    expect(cbo.parse("0101-05")).toBe("010105");
    expect(cbo.parse(" 0101 - 05 ")).toBe("010105");
    expect(cbo.parse("010 105")).toBe("010105");
    expect(cbo.parse("010105\n")).toBe("010105");
  });

  it("formats the printed mask and does not check the list", () => {
    expect(cbo.format("612510")).toBe("6125-10");
    expect(cbo.format("010106")).toBe("0101-06");
  });

  it("refuses a dot, a hyphen outside the printed place, and any other symbol with cbo.R2", () => {
    for (const value of ["0101.05", "010-105", "01010-5", "010105-", "0101\n05"]) {
      const e = thrown(() => cbo.parse(value));
      expect(e).toBeInstanceOf(BrasilInterfaceError);
      expect((e as BrasilInterfaceError).kind).toBe("invalid_input");
      expect((e as BrasilInterfaceError).rule).toBe("cbo.R2");
    }
  });

  it("refuses a wrong length or a letter with cbo.R1, and a symbol with cbo.R2", () => {
    for (const value of ["01010", "0101050", "0101-5", "0101O5", "", "   "]) {
      const e = thrown(() => cbo.format(value));
      expect((e as BrasilInterfaceError).rule).toBe("cbo.R1");
    }
    for (const value of ["０１０１０５", "010105é"]) {
      expect(thrown(() => cbo.format(value))).toMatchObject({ rule: "cbo.R2" });
    }
  });

  it("gives the first rule of cbo.R6 when two fail: the cap first, then the symbol", () => {
    expect((thrown(() => cbo.parse(`.${SPACE.repeat(256)}`)) as BrasilInterfaceError).rule).toBe(
      "cbo.R1",
    );
    expect((thrown(() => cbo.parse("01.A")) as BrasilInterfaceError).rule).toBe("cbo.R2");
  });

  it("counts the cap in code points, before the trim", () => {
    const astral = "\u{1F642}";
    expect(cbo.isValid(`010105${SPACE.repeat(250)}`)).toBe(true);
    expect(cbo.isValid(`010105${SPACE.repeat(251)}`)).toBe(false);
    expect((thrown(() => cbo.parse(`.${astral.repeat(129)}`)) as BrasilInterfaceError).rule).toBe(
      "cbo.R2",
    );
    expect((thrown(() => cbo.parse(`.${astral.repeat(256)}`)) as BrasilInterfaceError).rule).toBe(
      "cbo.R1",
    );
  });

  it("never throws for isValid or get: a bad value gives false or null", () => {
    expect(cbo.isValid(null as unknown as string)).toBe(false);
    expect(cbo.isValid(10105 as unknown as string)).toBe(false);
    expect(cbo.get(null as unknown as string)).toBeNull();
    expect(cbo.get("0101.05")).toBeNull();
  });

  it("looks up the record of a code in the list", () => {
    expect(cbo.get("0101-05")).toEqual({ code: "010105", title: "Oficial general da aeronáutica" });
    expect(cbo.get("251205")).toEqual({ code: "251205", title: "Economista" });
    expect(cbo.get("010106")).toBeNull();
    expect(cbo.isValid("010106")).toBe(false);
  });

  it("holds 2,694 codes, each of which passes isValid and whose record gives its title", () => {
    expect(rows).toHaveLength(2694);
    for (const [code, title] of rows) {
      expect(cbo.isValid(code)).toBe(true);
      expect(cbo.get(code)).toEqual({ code, title });
    }
  });
});
