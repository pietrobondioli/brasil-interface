import { afterEach, describe, expect, it, vi } from "vitest";
import * as bcbPtax from "../src/domains/bcbPtax.js";

// A fetch spy must not outlive its test, even when an assertion fails.
afterEach(() => {
  vi.restoreAllMocks();
});

describe("bcbPtax currency text (bcbPtax.R1, C-NORM-8, C-NORM-1)", () => {
  it("refuses text over the 256 code-point cap as invalid_argument, and a lone surrogate as invalid_input, with no request", async () => {
    const request = vi.spyOn(globalThis, "fetch");
    await expect(bcbPtax.getRate(`${"U".repeat(257)}`, "2024-03-15")).rejects.toMatchObject({
      kind: "invalid_argument",
      field: "currency",
    });
    await expect(bcbPtax.getRate("U\ud800S", "2024-03-15")).rejects.toMatchObject({
      kind: "invalid_input",
      field: "currency",
    });
    expect(request).not.toHaveBeenCalled();
  });
});

describe("bcbPtax closing bulletin (bcbPtax.R4, R5)", () => {
  function bulletin(type: string, time: string, buy: number, sell: number) {
    return { tipoBoletim: type, dataHoraCotacao: time, cotacaoCompra: buy, cotacaoVenda: sell };
  }
  function closing(time: string, buy: number, sell: number) {
    return bulletin("Fechamento PTAX", time, buy, sell);
  }
  function intraday(time: string, buy: number, sell: number) {
    return bulletin("Abertura PTAX", time, buy, sell);
  }

  /** Stubs fetch so the bulletins list answers every call. */
  function answerWith(value: unknown[]) {
    return vi
      .spyOn(globalThis, "fetch")
      .mockImplementation(async () => new Response(JSON.stringify({ value }), { status: 200 }));
  }

  it.each([
    [
      "the older bulletin first",
      [closing("2024-03-15 13:01:00.000", 1, 2), closing("2024-03-15 13:10:00.000", 4.9, 5)],
    ],
    [
      "the newer bulletin first",
      [closing("2024-03-15 13:10:00.000", 4.9, 5), closing("2024-03-15 13:01:00.000", 1, 2)],
    ],
  ])("takes the newest closing bulletin, with %s (bcbPtax.R4)", async (_, value) => {
    answerWith(value);
    expect(await bcbPtax.getRate("USD", "2024-03-15")).toMatchObject({ buy: "4.9", sell: "5" });
  });

  it("takes only the closing bulletin, not a later intraday one (bcbPtax.R4)", async () => {
    answerWith([
      closing("2024-03-15 13:10:00.000", 4.9, 5),
      intraday("2024-03-15 13:20:00.000", 7, 8),
    ]);
    expect(await bcbPtax.getRate("USD", "2024-03-15")).toMatchObject({ buy: "4.9", sell: "5" });
  });

  it("gives null when the only bulletin is intraday (bcbPtax.R5)", async () => {
    answerWith([intraday("2024-03-15 13:20:00.000", 7, 8)]);
    expect(await bcbPtax.getRate("USD", "2024-03-15")).toBeNull();
  });
});

describe("bcbPtax date, the ISO form only (C-SIG-10, bcbPtax.R2)", () => {
  it("refuses a signed or expanded year before any request", async () => {
    const request = vi.spyOn(globalThis, "fetch");
    for (const date of ["+010000-01", "-000001-01"]) {
      await expect(bcbPtax.getRate("USD", date)).rejects.toMatchObject({
        kind: "invalid_input",
        field: "date",
      });
    }
    expect(request).not.toHaveBeenCalled();
  });
});
