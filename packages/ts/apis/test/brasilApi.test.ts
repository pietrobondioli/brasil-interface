import { describe, expect, it } from "vitest";
import * as brasilApi from "../src/domains/brasilApi.js";

describe("brasilApi keys that are not valid text (C-NORM-1)", () => {
  it("refuses a lone surrogate as invalid_input before any request", async () => {
    await expect(brasilApi.cnpj("0000000000\ud80011")).rejects.toMatchObject({
      kind: "invalid_input",
      field: "cnpj",
      rule: "C-NORM-1",
    });
    await expect(brasilApi.ddd("1\ud800")).rejects.toMatchObject({
      kind: "invalid_input",
      field: "ddd",
      rule: "C-NORM-1",
    });
    await expect(brasilApi.registroBrAvailability("exemplo\ud800.br")).rejects.toMatchObject({
      kind: "invalid_input",
      field: "domain",
      rule: "C-NORM-1",
    });
  });
});
