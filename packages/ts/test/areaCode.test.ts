import { describe, expect, it } from "vitest";
import { areaCode } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("areaCode.getByMunicipalityCode", () => {
  it("gives the DDD of a current municipality (areaCode.R3)", () => {
    expect(areaCode.getByMunicipalityCode("1100015")).toBe("69");
    expect(areaCode.getByMunicipalityCode("5300108")).toBe("61");
    expect(areaCode.getByMunicipalityCode("3550308")).toBe("11");
  });

  it("trims the key and removes its spaces, but not hyphens (areaCode.R3)", () => {
    expect(areaCode.getByMunicipalityCode("1100015 ")).toBe("69");
    expect(areaCode.getByMunicipalityCode("1100 015")).toBe("69");
    expect(areaCode.getByMunicipalityCode("1100-015")).toBeNull();
  });

  it("gives null for a key of the wrong length or with a letter (areaCode.R3)", () => {
    expect(areaCode.getByMunicipalityCode("110001")).toBeNull();
    expect(areaCode.getByMunicipalityCode("11000150")).toBeNull();
    expect(areaCode.getByMunicipalityCode("a1100015")).toBeNull();
    expect(areaCode.getByMunicipalityCode("1100015a")).toBeNull();
  });
});

describe("areaCode.getInfo", () => {
  it("gives the UFs of a DDD, sorted, one or two of them (areaCode.R4, R6)", () => {
    expect(areaCode.getInfo("11")).toEqual({ ddd: "11", states: ["SP"] });
    expect(areaCode.getInfo("42")).toEqual({ ddd: "42", states: ["PR", "SC"] });
    expect(areaCode.getInfo("61")).toEqual({ ddd: "61", states: ["DF", "GO"] });
  });

  it("trims the DDD and removes its spaces (areaCode.R4)", () => {
    expect(areaCode.getInfo("11 ")).toEqual({ ddd: "11", states: ["SP"] });
    expect(areaCode.getInfo("1 1")).toEqual({ ddd: "11", states: ["SP"] });
  });

  it("names R4 for a value that is not two ASCII digits (areaCode.R4, C-NORM-4, C-NORM-7)", () => {
    for (const value of ["", "9", "091", "110", "a11", "1a", "１１"]) {
      expect(thrown(() => areaCode.getInfo(value))).toMatchObject({
        kind: "invalid_input",
        rule: "areaCode.R4",
      });
    }
  });

  it("names R1 for two digits that are not one of the 67 codes (areaCode.R1)", () => {
    for (const value of ["10", "20", "00"]) {
      expect(thrown(() => areaCode.getInfo(value))).toMatchObject({
        kind: "invalid_input",
        rule: "areaCode.R1",
      });
    }
  });
});

describe("areaCode.listByState", () => {
  it("lists the DDDs with a current row in the UF, sorted (areaCode.R5, R6)", () => {
    expect(areaCode.listByState("DF")).toEqual(["61"]);
    expect(areaCode.listByState("PR")).toEqual(["41", "42", "43", "44", "45", "46", "47", "49"]);
    expect(areaCode.listByState("SC")).toEqual(["42", "47", "48", "49"]);
  });

  it("takes the UF in any case, with spaces around it (C-NORM-9)", () => {
    expect(areaCode.listByState("df")).toEqual(["61"]);
    expect(areaCode.listByState(" PR ")).toEqual(["41", "42", "43", "44", "45", "46", "47", "49"]);
  });

  it("throws invalid_argument for a UF that is not one of the 27 (areaCode.R5)", () => {
    expect(thrown(() => areaCode.listByState("XX"))).toMatchObject({ kind: "invalid_argument" });
  });
});
