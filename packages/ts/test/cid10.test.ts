import { describe, expect, it } from "vitest";
import { cid10 } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("cid10", () => {
  it("accepts a 4-character subcategory, with the dot or without, in any case", () => {
    expect(cid10.isValid("A00.0")).toBe(true);
    expect(cid10.isValid("A000")).toBe(true);
    expect(cid10.isValid(" a00.0 ")).toBe(true);
    expect(cid10.isValid("U80.1")).toBe(true);
  });

  it("accepts a 3-character category with no subdivision, and rejects one with subdivisions", () => {
    expect(cid10.isValid("A09")).toBe(true);
    expect(cid10.isValid("B99")).toBe(true);
    expect(cid10.isValid("A00")).toBe(false);
    expect(cid10.isValid("U80")).toBe(false);
  });

  it("rejects a code that is not in the list, of the wrong shape, or with a letter O for a zero", () => {
    expect(cid10.isValid("A.00")).toBe(false);
    expect(cid10.isValid("A0000")).toBe(false);
    expect(cid10.isValid("1A00")).toBe(false);
    expect(cid10.isValid("A0O.0")).toBe(false);
    expect(cid10.isValid("Ａ00.0")).toBe(false);
    expect(cid10.isValid("")).toBe(false);
    expect(cid10.isValid(`A${"0".repeat(256)}`)).toBe(false);
  });

  it("gives false, not a throw, for a value that is not a string", () => {
    expect(cid10.isValid(1 as unknown as string)).toBe(false);
  });

  it("formats as AAA.D for 4 characters and AAA for 3", () => {
    expect(cid10.format("A00.0")).toBe("A00.0");
    expect(cid10.format("a000")).toBe("A00.0");
    expect(cid10.format("A.09")).toBe("A09");
    expect(cid10.format("A00")).toBe("A00");
  });

  it("parses to the canonical form with no dot", () => {
    expect(cid10.parse("A00.0")).toBe("A000");
    expect(cid10.parse(" U80.1 ")).toBe("U801");
    expect(cid10.parse("a09")).toBe("A09");
    expect(cid10.parse("A00")).toBe("A00");
  });

  it("names the rule a wrong shape breaks", () => {
    expect(thrown(() => cid10.format("A0000"))).toMatchObject({
      kind: "invalid_input",
      rule: "cid10.R1",
    });
    expect(thrown(() => cid10.parse("A0O.0"))).toMatchObject({
      kind: "invalid_input",
      rule: "cid10.R1",
    });
    expect(thrown(() => cid10.parse(1 as unknown as string))).toMatchObject({
      kind: "invalid_input",
      rule: "cid10.R1",
    });
    expect(thrown(() => cid10.format("A!00"))).toMatchObject({
      kind: "invalid_input",
      rule: "cid10.R2",
    });
  });

  it("returns the record of a code in the list, with the flags as null when empty", () => {
    expect(cid10.get("A00.0")).toEqual({
      code: "A000",
      description: "Cólera devida a Vibrio cholerae 01, biótipo cholerae",
      classif: null,
      restrSexo: null,
      causaObito: null,
    });
    expect(cid10.get("Z99.9")).toMatchObject({ code: "Z999" });
  });

  it("returns the flags the source gives: CLASSIF, RESTRSEXO and CAUSAOBITO", () => {
    expect(cid10.get("D630")).toMatchObject({ classif: "*", restrSexo: null, causaObito: null });
    expect(cid10.get("A065")).toMatchObject({ classif: "+", restrSexo: null, causaObito: null });
    expect(cid10.get("A34")).toMatchObject({ classif: null, restrSexo: "F", causaObito: null });
    expect(cid10.get("B260")).toMatchObject({ classif: "+", restrSexo: "M", causaObito: null });
    expect(cid10.get("A311")).toMatchObject({ classif: null, restrSexo: null, causaObito: "N" });
  });

  it("returns null for a code that is not in the list, malformed or not a string", () => {
    expect(cid10.get("A00")).toBeNull();
    expect(cid10.get("")).toBeNull();
    expect(cid10.get("1A00")).toBeNull();
    expect(cid10.get(1 as unknown as string)).toBeNull();
  });
});
