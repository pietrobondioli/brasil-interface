import { describe, expect, it } from "vitest";
import { date } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("date.convertToWords", () => {
  it("writes an existing ISO date in words and rejects the rest as invalid_input", () => {
    expect(date.convertToWords("2024-03-02")).toBe("dois de março de dois mil e vinte e quatro");
    expect(thrown(() => date.convertToWords("2024-04-31"))).toMatchObject({
      kind: "invalid_input",
    });
  });
});
