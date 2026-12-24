import { describe, expect, it } from "vitest";
import { boleto } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("boleto.generate", () => {
  it("gives values that pass isValid and that getInfo accepts, plain and formatted", () => {
    for (let i = 0; i < 200; i += 1) {
      const barcode = boleto.generate();
      expect(boleto.isValid(barcode)).toBe(true);
      expect(() => boleto.getInfo(barcode)).not.toThrow();

      const line = boleto.generate({ formatted: true });
      expect(boleto.isValid(line)).toBe(true);
      expect(() => boleto.getInfo(line)).not.toThrow();
    }
  });
});

describe("boleto, shapes, letters and amounts", () => {
  it("refuses a value of the wrong shape, and names R2 for letters in a barcode", () => {
    expect(boleto.isValid("12345")).toBe(false);
    expect(thrown(() => boleto.parse("a".repeat(44)))).toMatchObject({ rule: "boleto.R2" });
  });

  it("keeps the zeros inside an amount, and only drops the leading ones (R16, R22)", () => {
    expect(boleto.getInfo("00191000010050000000000000000000000000000000")).toMatchObject({
      type: "bancario",
      bankCode: "001",
      amount: "10050000.00",
    });
  });

  it("refuses an asOf that is not text as invalid_argument, not a crash (C-OPT-2)", () => {
    expect(
      thrown(() =>
        boleto.getInfo("00191000010050000000000000000000000000000000", {
          asOf: Symbol("x"),
        } as never),
      ),
    ).toMatchObject({ kind: "invalid_argument", field: "asOf" });
  });

  it("names boleto.generate in an option error", () => {
    expect(thrown(() => boleto.generate({ obfusc: true } as never))).toMatchObject({
      kind: "invalid_argument",
      function: "boleto.generate",
    });
  });
});
