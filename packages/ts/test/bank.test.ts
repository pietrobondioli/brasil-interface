import { describe, expect, it } from "vitest";
import { bank } from "../src/index.js";

describe("bank", () => {
  it("finds a participant by its 3-digit clearing code, after trimming", () => {
    expect(bank.getByCode("001")).toEqual({
      ispb: "00000000",
      shortName: "BCO DO BRASIL S.A.",
      code: "001",
      participatesInCompe: true,
      mainAccess: "RSFN",
      fullName: "Banco do Brasil S.A.",
      startDate: "2002-04-22",
    });
    expect(bank.getByCode(" 341 ")?.ispb).toBe("60701190");
    expect(bank.getByCode("104")?.shortName).toBe("CAIXA ECONOMICA FEDERAL");
  });

  it("finds a participant by its 8-digit ISPB, with no clearing code when it has none (DEC-110)", () => {
    expect(bank.getByIspb("00000000")?.code).toBe("001");
    expect(bank.getByIspb("00038166")).toMatchObject({
      shortName: "Bacen",
      code: null,
      participatesInCompe: false,
    });
    expect(bank.getByIspb(" 28719664 ")).toMatchObject({ shortName: "Balcão B3", code: null });
  });

  it("gives null for a key that is absent, malformed or not a string (C-NULL-1)", () => {
    expect(bank.getByCode("000")).toBeNull();
    expect(bank.getByCode("0")).toBeNull();
    expect(bank.getByCode("1")).toBeNull();
    expect(bank.getByCode("01")).toBeNull();
    expect(bank.getByCode("n/a")).toBeNull();
    expect(bank.getByCode("")).toBeNull();
    expect(bank.getByCode("１２３")).toBeNull();
    expect(bank.getByCode("0".repeat(257))).toBeNull();
    expect(bank.getByCode(341 as unknown as string)).toBeNull();
    expect(bank.getByIspb("0000000")).toBeNull();
    expect(bank.getByIspb("000000000")).toBeNull();
    expect(bank.getByIspb("0000000a")).toBeNull();
    expect(bank.getByIspb("001")).toBeNull();
    expect(bank.getByIspb(0 as unknown as string)).toBeNull();
  });

  it("lists the 474 participants in ascending ISPB order", () => {
    const all = bank.list();
    expect(all).toHaveLength(474);
    expect(all[0]?.ispb).toBe("00000000");
    expect(all.every((row, i) => i === 0 || (all[i - 1]?.ispb ?? "") < row.ispb)).toBe(true);
  });
});
