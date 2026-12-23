import { describe, expect, it } from "vitest";
import { serviceItem } from "../src/index.js";

const PROCESSAMENTO = /^Processamento, armazenamento ou hospedagem/u;

describe("serviceItem", () => {
  it("accepts the subitems with a wording, with a space inside and at the ends", () => {
    expect(serviceItem.isValid("1.01")).toBe(true);
    expect(serviceItem.isValid("40.01")).toBe(true);
    expect(serviceItem.isValid("1.03")).toBe(true);
    expect(serviceItem.isValid(" 1.02 ")).toBe(true);
    expect(serviceItem.isValid("1. 02")).toBe(true);
  });

  it("rejects a vetoed subitem, a leading zero, an item out of range, a wrong shape and a stray character", () => {
    expect(serviceItem.isValid("3.01")).toBe(false);
    expect(serviceItem.isValid("01.01")).toBe(false);
    expect(serviceItem.isValid("41.01")).toBe(false);
    expect(serviceItem.isValid("1.1")).toBe(false);
    expect(serviceItem.isValid("1.0100")).toBe(false);
    expect(serviceItem.isValid("1-01")).toBe(false);
    expect(serviceItem.isValid("1.0a")).toBe(false);
    expect(serviceItem.isValid("１.０１")).toBe(false);
    expect(serviceItem.isValid("1.01.")).toBe(false);
  });

  it("gives false, not a throw, for a value that is not a string or is over 256 characters", () => {
    expect(serviceItem.isValid(null as unknown as string)).toBe(false);
    expect(serviceItem.isValid(`1.01${" ".repeat(253)}`)).toBe(false);
  });

  it("returns the subitem with the wording in force", () => {
    expect(serviceItem.get("1.01")).toEqual({
      code: "1.01",
      description: "Análise e desenvolvimento de sistemas.",
    });
    expect(serviceItem.get(" 1.02 ")?.description).toBe("Programação.");
    expect(serviceItem.get("1.03")?.description).toMatch(PROCESSAMENTO);
  });

  it("gives null for a vetoed subitem, a wrong shape and a value that is not a string", () => {
    expect(serviceItem.get("3.01")).toBeNull();
    expect(serviceItem.get("01.01")).toBeNull();
    expect(serviceItem.get("41.01")).toBeNull();
    expect(serviceItem.get(null as unknown as string)).toBeNull();
  });
});
