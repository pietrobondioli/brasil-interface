import { describe, expect, it } from "vitest";
import * as pins from "../src/generated/pins.js";
import { cpf } from "../src/index.js";

describe("generated pins", () => {
  it("bind each pinned signature to the library function", () => {
    expect(pins.pinCpfIsValid).toBe(cpf.isValid);
    expect(Object.values(pins).every((v) => v !== undefined)).toBe(true);
  });
});
