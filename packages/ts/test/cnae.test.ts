import { describe, expect, it } from "vitest";
import { cnae } from "../src/index.js";
import { thrown } from "./helpers.js";

const CAP_OK = `4929902${" ".repeat(249)}`; // 256 code points before trim
const CAP_NO = `4929902${" ".repeat(250)}`; // 257 code points before trim
const TRANSPORT = {
  code: "4929902",
  description:
    "TRANSPORTE RODOVIÁRIO COLETIVO DE PASSAGEIROS, SOB REGIME DE FRETAMENTO, INTERMUNICIPAL, INTERESTADUAL E INTERNACIONAL",
};

describe("cnae", () => {
  it("accepts the codes of the list in their forms: digits, the printed form, spaces at any place, the ends", () => {
    for (const v of [
      "4929902",
      "4929-9/02",
      " 4929902 ",
      "49 29902",
      "4929 -9/ 02",
      "4929902\n",
      "9700500",
      CAP_OK,
    ]) {
      expect(cnae.isValid(v)).toBe(true);
    }
  });

  it("rejects codes outside the list, a wrong count, a symbol, a letter, an accent, other digits, the cap", () => {
    for (const v of [
      "0111300",
      "0000000",
      "",
      "   ",
      "492990",
      "49299022",
      "49.29902",
      "49.29-9-02",
      "4929-9-02",
      "4929-9/0",
      "4929x02",
      "4929É02",
      "４９２９９０２",
      "٤٩٢٩٩٠٢",
      "4929\n902",
      "4929.9x2",
      CAP_NO,
    ]) {
      expect(cnae.isValid(v)).toBe(false);
    }
  });

  it("refuses the printed form with extra text before or after it, and names R1 for a letter beside a space", () => {
    expect(cnae.isValid("x4929-9/02")).toBe(false);
    expect(cnae.isValid("4929-9/02x")).toBe(false);
    expect(thrown(() => cnae.parse("4929 9x2"))).toMatchObject({ rule: "cnae.R1" });
  });

  it("gives false, not a throw, for a value that is not a string", () => {
    expect(cnae.isValid(null as unknown as string)).toBe(false);
    expect(cnae.isValid(4929902 as unknown as string)).toBe(false);
  });

  it("returns the record with the description as served, accents kept", () => {
    expect(cnae.get("4929902")).toEqual(TRANSPORT);
    expect(cnae.get("4929-9/02")).toEqual(TRANSPORT);
    expect(cnae.get(" 4929902 ")).toEqual(TRANSPORT);
    expect(cnae.get(CAP_OK)).toEqual(TRANSPORT);
    expect(cnae.get("0111301")).toEqual({ code: "0111301", description: "CULTIVO DE ARROZ" });
  });

  it("keeps the spaces the API serves in a description", () => {
    expect(cnae.get("5611205")?.description).toBe(
      "BARES E OUTROS ESTABELECIMENTOS ESPECIALIZADOS EM SERVIR BEBIDAS, COM ENTRETENIMENTO ",
    );
  });

  it("gives null for a code not in the list or a malformed key, never a throw", () => {
    for (const v of ["0111300", "0000000", "", "   ", "492990", "49.29902", "4929x02", CAP_NO]) {
      expect(cnae.get(v)).toBeNull();
    }
    expect(cnae.get(null as unknown as string)).toBeNull();
    expect(cnae.get(4929902 as unknown as string)).toBeNull();
  });

  it("formats as NNNN-N/NN, after trimming and removing spaces, without checking the list", () => {
    expect(cnae.format("4929902")).toBe("4929-9/02");
    expect(cnae.format("0111301")).toBe("0111-3/01");
    expect(cnae.format("4929-9/02")).toBe("4929-9/02");
    expect(cnae.format(" 49 29902 ")).toBe("4929-9/02");
    expect(cnae.format("0000000")).toBe("0000-0/00");
    expect(cnae.format(CAP_OK)).toBe("4929-9/02");
  });

  it("parses to the seven digits, also for a code that is not in the list", () => {
    expect(cnae.parse("4929-9/02")).toBe("4929902");
    expect(cnae.parse("0111-3/01")).toBe("0111301");
    expect(cnae.parse("4929 -9/ 02")).toBe("4929902");
    expect(cnae.parse("0000000")).toBe("0000000");
    expect(cnae.parse(CAP_OK)).toBe("4929902");
  });

  it.each([
    ["492990", "cnae.R1"],
    ["49299022", "cnae.R1"],
    ["", "cnae.R1"],
    ["   ", "cnae.R1"],
    ["4929x02", "cnae.R1"],
    ["4929A-9/02", "cnae.R1"],
    ["4929É02", "cnae.R3"],
    ["４９２９９０２", "cnae.R3"],
    ["4929\n902", "cnae.R3"],
    [CAP_NO, "cnae.R1"],
    [null, "cnae.R1"],
    [4929902, "cnae.R1"],
    ["49.29902", "cnae.R3"],
    ["49.29-9-02", "cnae.R3"],
    ["4929-9-02", "cnae.R3"],
    ["4929-9/0", "cnae.R3"],
    ["4929-902", "cnae.R3"],
    ["4929.9x2", "cnae.R3"],
  ])("names the rule %j breaks: %s (DEC-211)", (value, rule) => {
    for (const call of [cnae.format, cnae.parse]) {
      const e = thrown(() => call(value as unknown as string));
      expect(e).toMatchObject({ kind: "invalid_input", rule });
    }
  });
});
