import { describe, expect, it } from "vitest";
import { state } from "../src/index.js";
import { thrown } from "./helpers.js";

describe("state", () => {
  it("finds a state by its 2-digit IBGE code, after trimming", () => {
    expect(state.getByIbgeCode("35")).toEqual({
      ibgeCode: "35",
      uf: "SP",
      name: "São Paulo",
      region: "SE",
    });
    expect(state.getByIbgeCode(" 11 ")).toMatchObject({ uf: "RO", region: "N" });
  });

  it("gives null for a key that is absent, malformed or not a string (C-NULL-1)", () => {
    expect(state.getByIbgeCode("99")).toBeNull();
    expect(state.getByIbgeCode("3")).toBeNull();
    expect(state.getByIbgeCode("3 5")).toBeNull();
    expect(state.getByIbgeCode("003")).toBeNull();
    expect(state.getByIbgeCode("SP")).toBeNull();
    expect(state.getByIbgeCode("")).toBeNull();
    expect(state.getByIbgeCode("0".repeat(257))).toBeNull();
    expect(state.getByIbgeCode(35 as unknown as string)).toBeNull();
    expect(state.getNameByCode("99")).toBeNull();
    expect(state.getNameByCode(35 as unknown as string)).toBeNull();
  });

  it("gives the name of a state by its code, with accents", () => {
    expect(state.getNameByCode("35")).toBe("São Paulo");
    expect(state.getNameByCode(" 15 ")).toBe("Pará");
  });

  it("finds a state by name, ignoring accents, case and repeated spaces (state.R7)", () => {
    expect(state.getCodeByName("Pará")).toBe("15");
    expect(state.getCodeByName("sao  paulo")).toBe("35");
    expect(state.getCodeByName("  São   Paulo ")).toBe("35");
    expect(state.getCodeByName("ESPÍRITO SANTO")).toBe("32");
    expect(state.getCodeByName("Ceara")).toBe("23");
    expect(state.getCodeByName("Sérgipe")).toBe("28");
    expect(state.getCodeByName("Mato Grosso do Súl")).toBe("50");
    expect(state.getCodeByName("Rio  Grande do  Norte")).toBe("24");
  });

  it("gives null when no name matches exactly, or the name is empty or not a string", () => {
    expect(state.getCodeByName("Par")).toBeNull();
    expect(state.getCodeByName("saopaulo")).toBeNull();
    expect(state.getCodeByName("Fernando de Noronha")).toBeNull();
    expect(state.getCodeByName("")).toBeNull();
    expect(state.getCodeByName("   ")).toBeNull();
    expect(state.getCodeByName("a".repeat(257))).toBeNull();
    expect(state.getCodeByName(15 as unknown as string)).toBeNull();
  });

  it("gives the UTC offset of each UF as -HH:MM (state.R8 to state.R10)", () => {
    expect(state.getTimezone("AC")).toBe("-05:00");
    expect(state.getTimezone("DF")).toBe("-03:00");
    expect(state.getTimezone("MS")).toBe("-04:00");
    expect(state.getTimezone("sp")).toBe("-03:00");
    expect(state.getTimezone(" rr ")).toBe("-04:00");
    expect(state.getTimezone(`SP${" ".repeat(300)}`)).toBe("-03:00");
  });

  it("raises unsupported for AM, whose offset depends on a municipality table (state.R11)", () => {
    expect(thrown(() => state.getTimezone("AM"))).toMatchObject({
      kind: "unsupported",
      function: "state.getTimezone",
      rule: "state.R11",
    });
  });

  it("gives the capital of each UF as a municipality name (state.R13)", () => {
    expect(state.getCapital("SP")).toBe("São Paulo");
    expect(state.getCapital("DF")).toBe("Brasília");
    expect(state.getCapital("AC")).toBe("Rio Branco");
    expect(state.getCapital(" am ")).toBe("Manaus");
  });

  it("raises invalid_argument for a UF that is not one of the 27, or not text (state.R5)", () => {
    expect(thrown(() => state.getCapital("XX"))).toMatchObject({
      kind: "invalid_argument",
      function: "state.getCapital",
      field: "uf",
      rule: "state.R5",
    });
    for (const uf of ["XX", 51, null, {}]) {
      expect(thrown(() => state.getTimezone(uf as unknown as string))).toMatchObject({
        kind: "invalid_argument",
        field: "uf",
        rule: "state.R5",
      });
    }
  });
});

describe("state lists", () => {
  it("lists the 27 UFs in ascending IBGE code order (C-NULL-2)", () => {
    const all = state.list();
    expect(all).toHaveLength(27);
    expect(all[0]).toEqual({ ibgeCode: "11", uf: "RO", name: "Rondônia", region: "N" });
    expect(all[26]).toEqual({ ibgeCode: "53", uf: "DF", name: "Distrito Federal", region: "CO" });
    expect(all.every((row, i) => i === 0 || (all[i - 1]?.ibgeCode ?? "") < row.ibgeCode)).toBe(
      true,
    );
  });

  it("lists the states of one region, trimmed and case-folded (state.R6)", () => {
    expect(state.listByRegion("SE").map((row) => row.uf)).toEqual(["MG", "ES", "RJ", "SP"]);
    expect(state.listByRegion("CO").map((row) => row.uf)).toEqual(["MS", "MT", "GO", "DF"]);
    expect(state.listByRegion(" n ")).toHaveLength(7);
    expect(state.listByRegion("ne")).toHaveLength(9);
    expect(state.listByRegion(`N${" ".repeat(300)}`)).toHaveLength(7);
  });

  it("raises invalid_argument for a region that is not N, NE, SE, S or CO (state.R6)", () => {
    for (const region of [
      "XX",
      "NORTE",
      "",
      "1",
      3 as unknown as string,
      null as unknown as string,
      {} as unknown as string,
    ]) {
      expect(thrown(() => state.listByRegion(region))).toMatchObject({
        kind: "invalid_argument",
        field: "region",
        rule: "state.R6",
      });
    }
  });

  it("lists the five regions in ascending code order", () => {
    expect(state.getRegions()).toEqual([
      { code: "CO", name: "Centro-Oeste" },
      { code: "N", name: "Norte" },
      { code: "NE", name: "Nordeste" },
      { code: "S", name: "Sul" },
      { code: "SE", name: "Sudeste" },
    ]);
  });
});
