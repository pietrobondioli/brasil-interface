import { describe, expect, it } from "vitest";
import * as cep from "../src/domains/cep.js";

describe("cep city and street (cep.R13, C-NORM-1)", () => {
  it("refuses a lone surrogate as invalid_input before any request", async () => {
    await expect(cep.getInfoByAddress("SP", "S\ud800ao", "Paulista")).rejects.toMatchObject({
      kind: "invalid_input",
      field: "city",
    });
    await expect(cep.getInfoByAddress("SP", "Sao", "\udc00Paulista")).rejects.toMatchObject({
      kind: "invalid_input",
      field: "street",
    });
  });
});

describe("cep options", () => {
  it("takes null options as no options", async () => {
    await expect(cep.getAddressInfo("1", null as never)).rejects.toMatchObject({
      kind: "invalid_input",
      rule: "cep.R1",
    });
  });
});
