import { describe, expect, it } from "vitest";
import { SPEC_VERSION } from "../src/index.js";

describe("SPEC_VERSION (C-VER-1)", () => {
  it("is the version of spec/catalog/catalog.json this package implements", () => {
    expect(SPEC_VERSION).toBe("0.1.0");
  });
});
