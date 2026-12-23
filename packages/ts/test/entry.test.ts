import { describe, expect, it } from "vitest";
import * as core from "../src/index.js";
import { cpf } from "../src/index.js";
import { BrasilInterfaceError } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("package entry", () => {
  it("exposes one namespace per domain and the error class at the root", () => {
    expect(Object.keys(core).sort((a, b) => a.localeCompare(b))).toEqual(
      [
        "BrasilInterfaceError",
        "boleto",
        "bank",
        "caepf",
        "cei",
        "cep",
        "cid10",
        "cns",
        "cest",
        "cfop",
        "cnh",
        "cno",
        "cnpj",
        "cpf",
        "creditCard",
        "csosn",
        "cst",
        "currency",
        "date",
        "email",
        "gtin",
        "iban",
        "isbn",
        "ie",
        "licensePlate",
        "legalProcess",
        "municipality",
        "nfeKey",
        "nfseKey",
        "passport",
        "phone",
        "pis",
        "pixCode",
        "renavam",
        "rg",
        "state",
        "SPEC_VERSION",
        "vin",
        "voterId",
      ].sort((a, b) => a.localeCompare(b)),
    );
    expect(typeof cpf.isValid).toBe("function");
  });

  it("returns false, not a throw, for non-string values in isValid", () => {
    expect(cpf.isValid(52_998_224_725 as unknown as string)).toBe(false);
    expect(thrown(() => cpf.parse(52_998_224_725 as unknown as string))).toBeInstanceOf(
      BrasilInterfaceError,
    );
  });
});
