import { describe, expect, it } from "vitest";
import * as cep from "../src/domains/cep.js";
import type { BrasilInterfaceApiError } from "../src/errors.js";
import { numbersAsText } from "../src/http.js";
import { by, Item, NUMBER_KEY } from "../src/reply.js";

/** A reply with one field `v`, whose number is `json` as the reply writes it. */
function numberItem(json: string): Item {
  return new Item("x.y", JSON.parse(numbersAsText(`{"v": ${json}}`)));
}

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

  it("keeps the digits of a decimal, and refuses an exponent (brasilApi.R18)", () => {
    expect(numberItem("0.0000001").decimal("v")).toBe("0.0000001");
    expect(numberItem("13.75").decimal("v")).toBe("13.75");
    expect(numberItem("13.50").decimal("v")).toBe("13.5");
    expect(numberItem("13.0").decimal("v")).toBe("13");
    expect(numberItem("-2").decimal("v")).toBe("-2");
    expect(kindOf(() => numberItem("1e-3").decimal("v"))).toBe("upstream");
    expect(kindOf(() => numberItem("[1]").decimal("v"))).toBe("upstream");
    expect(kindOf(() => numberItem("null").decimal("v"))).toBe("upstream");
  });

  it("leaves a number inside a string alone", () => {
    expect(JSON.parse(numbersAsText('{"v": "1e-3 and 2"}'))).toEqual({ v: "1e-3 and 2" });
  });

  it("refuses a value that is an object but not a number marker", () => {
    expect(kindOf(() => new Item("x.y", { v: { [NUMBER_KEY]: "1", extra: 2 } }).decimal("v"))).toBe(
      "upstream",
    );
    expect(kindOf(() => new Item("x.y", { v: { [NUMBER_KEY]: 1 } }).decimal("v"))).toBe("upstream");
  });

  it("refuses a reply that writes the number marker of its own, as a forged number", () => {
    // A reply cannot learn the key drawn for this process, so an object that copies the old fixed key is text.
    const forged = '{"v": {"\\u0001": "13.75"}}';
    expect(kindOf(() => new Item("x.y", JSON.parse(forged)).decimal("v"))).toBe("upstream");
    expect(kindOf(() => new Item("x.y", JSON.parse(numbersAsText(forged))).decimal("v"))).toBe(
      "upstream",
    );
  });

  it("sorts equal keys as equal", () => {
    const same = by((s: string) => s);
    expect(same("a", "a")).toBe(0);
    expect(same("a", "b")).toBe(-1);
    expect(same("b", "a")).toBe(1);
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

describe("long input", () => {
  it("trims a long run of zeros at the end only, and takes an unclosed string whole", () => {
    const zeros = "0".repeat(100_000);
    expect(numberItem(`2.${zeros}`).decimal("v")).toBe("2");
    expect(numberItem(`2.${zeros}1`).decimal("v")).toBe(`2.${zeros}1`);
    const unclosed = `"${'\\"'.repeat(100_000)}`;
    expect(numbersAsText(unclosed)).toBe(unclosed);
  });
});

describe("digit fields (brasilApi.R4, R12, R14)", () => {
  it("keeps exactly the digits asked for, once the dots are dropped", () => {
    expect(new Item("x.y", { v: "13000000000" }).digits("v", 11)).toBe("13000000000");
    expect(new Item("x.y", { v: "8471.30.12" }).digits("v", 8, /\./gu)).toBe("84713012");
  });

  it("refuses another count or a non-digit as upstream", () => {
    expect(kindOf(() => new Item("x.y", { v: "1234" }).digits("v", 8))).toBe("upstream");
    expect(kindOf(() => new Item("x.y", { v: "1234567a" }).digits("v", 8))).toBe("upstream");
  });
});
