import { describe, expect, it } from "vitest";
import * as cep from "../src/domains/cep.js";
import type { BrasilInterfaceApiError } from "../src/errors.js";
import { Item } from "../src/reply.js";

/** The kind of the error a call raises, or undefined when it does not raise. */
function kindOf(run: () => unknown): string | undefined {
  try {
    run();
    return undefined;
  } catch (error) {
    return (error as BrasilInterfaceApiError).kind;
  }
}

describe("reply shapes", () => {
  it("refuses an optional integer that is not one (C-ERR-2)", () => {
    expect(kindOf(() => new Item("x.y", { n: "1" }).optInt("n"))).toBe("upstream");
  });

  it("refuses a decimal that is not a JSON number (brasilApi.R18)", () => {
    expect(kindOf(() => new Item("x.y", { v: "13.75" }).decimal("v"))).toBe("upstream");
  });
});

describe("cep options", () => {
  it("refuses options that are not an object (C-OPT-1)", async () => {
    const options = 5 as unknown as cep.GetAddressInfoOptions;
    await expect(cep.getAddressInfo("01001000", options)).rejects.toMatchObject({
      kind: "invalid_argument",
      rule: "C-OPT-1",
    });
  });
});
