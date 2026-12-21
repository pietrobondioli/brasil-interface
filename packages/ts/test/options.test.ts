// What a JavaScript caller can pass where TypeScript would stop a typed one (C-OPT-1, C-OPT-2).
import { describe, expect, it } from "vitest";
import { BrasilInterfaceError, cnpj, cpf, ie, voterId } from "../src/index.js";
import { thrown } from "./helpers.js";

const CNPJ = "12ABC34501DE35";
const BAD = { kind: "invalid_argument", field: "options" };

describe("an options value", () => {
  it.each(["strict", 1, true, null, ["mode"], new Map([["mode", "strict"]])])(
    "is refused when it is %o",
    (options) => {
      expect(thrown(() => voterId.isValid("000000000108", options as never))).toMatchObject({
        ...BAD,
        function: "voterId.isValid",
      });
    },
  );

  it("names the unknown key and the bad option", () => {
    const format = cpf.format as (value: string, options: unknown) => string;
    expect(thrown(() => format("52998224725", { mask: true }))).toMatchObject({ field: "mask" });
    expect(thrown(() => format("52998224725", { obfuscate: "yes" }))).toMatchObject({
      field: "obfuscate",
    });
  });
});

describe("a function with no options", () => {
  const format = cnpj.format as (value: string, extra?: unknown) => string;

  it.each([{ obfuscate: true }, "x", null, {}])("refuses %o as one more argument", (extra) => {
    expect(thrown(() => format(CNPJ, extra))).toMatchObject({ ...BAD, function: "cnpj.format" });
    const parse = ie.parse as (value: string, uf: string, extra: unknown) => string;
    expect(thrown(() => parse("110042490114", "SP", extra))).toMatchObject(BAD);
  });

  it("works in map and filter, which pass the index", () => {
    expect([CNPJ, CNPJ].map(cnpj.format)).toEqual(["12.ABC.345/01DE-35", "12.ABC.345/01DE-35"]);
    expect([CNPJ, "x"].filter(cnpj.isValid)).toEqual([CNPJ]);
    expect(format(CNPJ, undefined)).toBe("12.ABC.345/01DE-35");
  });
});

describe("BrasilInterfaceError", () => {
  it("has the five fields of C-ERR-3", () => {
    const e = new BrasilInterfaceError("invalid_input", "cpf.parse", "m", { rule: "cpf.R2" });
    expect({ ...e }).toMatchObject({
      kind: "invalid_input",
      function: "cpf.parse",
      rule: "cpf.R2",
      field: null,
    });
    expect(e.message).toBe("m");
  });
});
