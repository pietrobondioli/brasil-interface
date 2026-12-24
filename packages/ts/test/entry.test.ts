import { describe, expect, it } from "vitest";
import { registry } from "../src/generated/registry.js";
import * as core from "../src/index.js";
import { cpf } from "../src/index.js";
import { BrasilInterfaceError } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("package entry", () => {
  it("exposes one namespace per domain and the error class at the root", () => {
    const domains = new Set(Object.keys(registry).map((id) => id.slice(0, id.indexOf("."))));
    expect(Object.keys(core).sort((a, b) => a.localeCompare(b))).toEqual(
      ["BrasilInterfaceError", "SPEC_VERSION", ...domains].sort((a, b) => a.localeCompare(b)),
    );
    expect(typeof cpf.isValid).toBe("function");
  });

  it("returns false, not a throw, for non-string values in isValid", () => {
    expect(cpf.isValid(61_200_000_030 as unknown as string)).toBe(false);
    expect(thrown(() => cpf.parse(61_200_000_030 as unknown as string))).toBeInstanceOf(
      BrasilInterfaceError,
    );
  });
});

describe("package entry, names and version", () => {
  it("names the error class and gives the spec version (C-VER-1)", () => {
    expect(new BrasilInterfaceError("invalid_input", "x.y", "msg").name).toBe(
      "BrasilInterfaceError",
    );
    expect(core.SPEC_VERSION).toBe("0.1.0");
  });
});
