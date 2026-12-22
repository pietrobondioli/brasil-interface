import { describe, expect, it } from "vitest";
import { cfop } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("cfop", () => {
  it("accepts the codes of the table, with the dot, without it, and with spaces at the ends", () => {
    expect(cfop.isValid("5.102")).toBe(true);
    expect(cfop.isValid("5102")).toBe(true);
    expect(cfop.isValid(" 5 102 ")).toBe(true);
    expect(cfop.isValid("1.255")).toBe(true);
    expect(cfop.isValid("5.949")).toBe(true);
  });

  it("rejects the group rows, the groups 4 and 9, a wrong length and a stray character", () => {
    expect(cfop.isValid("1.100")).toBe(false);
    expect(cfop.isValid("5.900")).toBe(false);
    expect(cfop.isValid("4.102")).toBe(false);
    expect(cfop.isValid("9.102")).toBe(false);
    expect(cfop.isValid("5.99")).toBe(false);
    expect(cfop.isValid("5.9999")).toBe(false);
    expect(cfop.isValid("5,102")).toBe(false);
    expect(cfop.isValid("５.１０２")).toBe(false);
    expect(cfop.isValid("")).toBe(false);
  });

  it("gives false, not a throw, for a value that is not a string or is over 256 characters", () => {
    expect(cfop.isValid(null as unknown as string)).toBe(false);
    expect(cfop.isValid("5".repeat(257))).toBe(false);
  });

  it("returns the record of a code: the X.XXX form, the wording in force, the direction and the destination", () => {
    expect(cfop.get("1.101")).toEqual({
      code: "1.101",
      description: "Compra para industrialização ou produção rural.",
      direction: "inbound",
      destination: "state",
    });
    expect(cfop.get("5102")).toMatchObject({
      code: "5.102",
      direction: "outbound",
      destination: "state",
    });
    expect(cfop.get("2.101")).toMatchObject({ direction: "inbound", destination: "otherStates" });
    expect(cfop.get("3.101")).toMatchObject({ direction: "inbound", destination: "abroad" });
    expect(cfop.get("6.101")).toMatchObject({ direction: "outbound", destination: "otherStates" });
  });

  it("gives the wording in force of 7.667 (Ajuste SINIEF 39/25)", () => {
    expect(cfop.get("7.667")).toEqual({
      code: "7.667",
      description: "Saída de combustíveis ou lubrificantes a consumidor ou usuário final.",
      direction: "outbound",
      destination: "abroad",
    });
  });

  it("gives null for a group row, an unknown code, a malformed key and a value that is not a string", () => {
    expect(cfop.get("1.100")).toBeNull();
    expect(cfop.get("4.102")).toBeNull();
    expect(cfop.get("5.9999")).toBeNull();
    expect(cfop.get("")).toBeNull();
    expect(cfop.get(null as unknown as string)).toBeNull();
  });

  it("formats as X.XXX and names R1 for a wrong length, R1 for a letter and R2 for another symbol", () => {
    expect(cfop.format("5102")).toBe("5.102");
    expect(cfop.format(" 5 102 ")).toBe("5.102");
    expect(cfop.format("9102")).toBe("9.102");
    expect(thrown(() => cfop.format("510"))).toMatchObject({
      kind: "invalid_input",
      rule: "cfop.R1",
    });
    expect(thrown(() => cfop.format("5x02"))).toMatchObject({
      kind: "invalid_input",
      rule: "cfop.R1",
    });
    expect(thrown(() => cfop.format("5,102"))).toMatchObject({
      kind: "invalid_input",
      rule: "cfop.R2",
    });
    expect(thrown(() => cfop.format(null as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "cfop.R1",
    });
  });

  it("returns the 4-digit canonical form and does not check the table", () => {
    expect(cfop.parse("5.102")).toBe("5102");
    expect(cfop.parse("9.102")).toBe("9102");
    expect(thrown(() => cfop.parse("5.9999"))).toMatchObject({
      kind: "invalid_input",
      rule: "cfop.R1",
    });
  });
});
