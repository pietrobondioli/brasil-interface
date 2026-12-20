import { describe, expect, it } from "vitest";
import * as core from "../src/index.js";
import { cpf } from "../src/index.js";
import { BrasilInterfaceError } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("package entry", () => {
  it("exposes one namespace per domain and the error class at the root", () => {
    expect(Object.keys(core).sort()).toEqual(
      ["BrasilInterfaceError", "cnh", "cnpj", "cpf", "pis", "renavam", "voterId"].sort(),
    );
    expect(typeof cpf.isValid).toBe("function");
  });

  it("returns false, not a throw, for non-string values in isValid", () => {
    expect(cpf.isValid(52998224725 as unknown as string)).toBe(false);
    expect(thrown(() => cpf.parse(52998224725 as unknown as string))).toBeInstanceOf(
      BrasilInterfaceError,
    );
  });
});
