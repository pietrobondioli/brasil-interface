import { describe, expect, it } from "vitest";
import { boleto } from "../src/index.js";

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
