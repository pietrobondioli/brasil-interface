import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { describe, expect, it } from "vitest";
import * as brasilApi from "../src/domains/brasilApi.js";

describe("brasilApi keys that are not valid text (C-NORM-1)", () => {
  it("refuses a lone surrogate as invalid_input before any request", async () => {
    await expect(brasilApi.cnpj("0000000000\ud80011")).rejects.toMatchObject({
      kind: "invalid_input",
      field: "cnpj",
      rule: "C-NORM-1",
    });
    await expect(brasilApi.ddd("1\ud800")).rejects.toMatchObject({
      kind: "invalid_input",
      field: "ddd",
      rule: "C-NORM-1",
    });
    await expect(brasilApi.registroBrAvailability("exemplo\ud800.br")).rejects.toMatchObject({
      kind: "invalid_input",
      field: "domain",
      rule: "C-NORM-1",
    });
  });
});

/** A loopback server that answers every request with `status` and `body`, and keeps the paths it got. */
async function serve(
  status: number,
  body: string,
): Promise<{ baseUrl: string; seen: string[]; close: () => void }> {
  const seen: string[] = [];
  const server = createServer((request, response) => {
    seen.push(request.url ?? "");
    response.writeHead(status, { "content-type": "application/json" });
    response.end(body);
  });
  await new Promise<void>((resolve) => {
    server.listen(0, "127.0.0.1", resolve);
  });
  const { port } = server.address() as AddressInfo;
  return {
    baseUrl: `http://127.0.0.1:${port}`,
    seen,
    close: () => {
      server.close();
      server.closeAllConnections();
    },
  };
}

/** The error of a call that must fail, or undefined when it did not. */
async function outcome(call: Promise<unknown>): Promise<unknown> {
  try {
    await call;
    return undefined;
  } catch (error) {
    return error;
  }
}

describe("brasilApi keys: separators, case, length and range (brasilApi.R3, R8, R11, R13, R16, R19)", () => {
  it("drops the dots of an NCM code before it asks", async () => {
    const { baseUrl, seen, close } = await serve(404, "{}");
    try {
      expect(await brasilApi.ncm("2106.90.10", { baseUrl })).toBeNull();
      expect(seen).toEqual(["/api/ncm/v1/21069010"]);
    } finally {
      close();
    }
  });

  it("refuses an ISBN reply whose digits are not 13 in a row, even with the word undefined in them (brasilApi.R12)", async () => {
    const body = JSON.stringify({
      isbn: "undefined9780306406157",
      title: "T",
      subtitle: null,
      authors: [],
      publisher: null,
      year: null,
    });
    const { baseUrl, close } = await serve(200, body);
    try {
      expect(await outcome(brasilApi.isbn("9780306406157", { baseUrl }))).toMatchObject({
        kind: "upstream",
        function: "brasilApi.isbn",
      });
    } finally {
      close();
    }
  });

  it("drops the hyphens of an ISBN and writes its check digit in upper case", async () => {
    const { baseUrl, seen, close } = await serve(404, "{}");
    try {
      await outcome(brasilApi.isbn("0-8044-2957-x", { baseUrl }));
      expect(seen).toEqual(["/api/isbn/v1/080442957X"]);
    } finally {
      close();
    }
  });

  it.each([1899, 2200])("refuses the year %i before any request (brasilApi.R8)", async (year) => {
    const { baseUrl, seen, close } = await serve(200, "[]");
    try {
      expect(await outcome(brasilApi.holidays(year, { baseUrl }))).toMatchObject({
        kind: "invalid_argument",
        rule: "brasilApi.R8",
        field: "year",
      });
      expect(seen).toHaveLength(0);
    } finally {
      close();
    }
  });

  it.each([1900, 2199])(
    "takes the year %i at the edge of the range (brasilApi.R8)",
    async (year) => {
      const { baseUrl, seen, close } = await serve(404, "{}");
      try {
        await outcome(brasilApi.holidays(year, { baseUrl }));
        expect(seen).toEqual([`/api/feriados/v1/${year}`]);
      } finally {
        close();
      }
    },
  );

  it("takes a .br domain whose label has the usual shape, but not a bare one (brasilApi.R16)", async () => {
    const { baseUrl, seen, close } = await serve(404, "{}");
    try {
      await outcome(brasilApi.registroBrAvailability("a.com.br", { baseUrl }));
      expect(seen).toEqual(["/api/registrobr/v1/a.com.br"]);
    } finally {
      close();
    }
  });

  it("takes a domain of 253 characters and refuses 254 (brasilApi.R16)", async () => {
    const { baseUrl, seen, close } = await serve(404, "{}");
    try {
      await outcome(brasilApi.registroBrAvailability(`${"a".repeat(250)}.br`, { baseUrl }));
      expect(seen).toHaveLength(1);
      expect(
        await outcome(brasilApi.registroBrAvailability(`${"a".repeat(251)}.br`, { baseUrl })),
      ).toMatchObject({ kind: "invalid_argument", rule: "brasilApi.R16" });
      expect(seen).toHaveLength(1);
    } finally {
      close();
    }
  });
});

describe("brasilApi lists come in order, and name the function when they fail (C-NULL-2)", () => {
  it("sorts the banks by ISPB and keeps their fields", async () => {
    const { baseUrl, close } = await serve(
      200,
      JSON.stringify([
        { ispb: "2", name: "B", code: 2, fullName: "Banco B" },
        { ispb: "1", name: "A", code: 1, fullName: "Banco A" },
      ]),
    );
    try {
      expect(await brasilApi.banks({ baseUrl })).toEqual([
        { ispb: "1", name: "A", code: 1, fullName: "Banco A" },
        { ispb: "2", name: "B", code: 2, fullName: "Banco B" },
      ]);
    } finally {
      close();
    }
  });

  it("sorts the pix participants by ISPB", async () => {
    function row(ispb: string) {
      return {
        ispb,
        nome: `N${ispb}`,
        nome_reduzido: `R${ispb}`,
        modalidade_participacao: "DIRETA",
        tipo_participacao: "PSTI",
        inicio_operacao: null,
      };
    }
    const { baseUrl, close } = await serve(200, JSON.stringify([row("9"), row("3")]));
    try {
      const got = await brasilApi.pixParticipants({ baseUrl });
      expect(got.map((p) => p.ispb)).toEqual(["3", "9"]);
    } finally {
      close();
    }
  });

  it("sorts the holidays by date and then by name", async () => {
    const { baseUrl, close } = await serve(
      200,
      JSON.stringify([
        { date: "2024-12-25", name: "Natal", type: "nacional" },
        { date: "2024-01-01", name: "Ano", type: "nacional" },
        { date: "2024-01-01", name: "Abc", type: "nacional" },
      ]),
    );
    try {
      const got = await brasilApi.holidays(2024, { baseUrl });
      expect(got.map((h) => `${h.date} ${h.name}`)).toEqual([
        "2024-01-01 Abc",
        "2024-01-01 Ano",
        "2024-12-25 Natal",
      ]);
    } finally {
      close();
    }
  });

  it("names the function of a fipe reply that is not a list", async () => {
    const { baseUrl, close } = await serve(200, "{}");
    try {
      expect(await outcome(brasilApi.fipe({ baseUrl }))).toMatchObject({
        kind: "upstream",
        message: "brasilApi.fipe: the reply has an unknown shape",
      });
    } finally {
      close();
    }
  });

  it("names the function of a pix reply that is not a list", async () => {
    const { baseUrl, close } = await serve(200, "{}");
    try {
      expect(await outcome(brasilApi.pixParticipants({ baseUrl }))).toMatchObject({
        kind: "upstream",
        message: "brasilApi.pixParticipants: the reply has an unknown shape",
      });
    } finally {
      close();
    }
  });

  it("names the function of a CPTEC day that has no fields", async () => {
    const { baseUrl, close } = await serve(
      200,
      JSON.stringify({ cidade: "SP", estado: "SP", atualizado_em: "2026-01-01", clima: [{}] }),
    );
    try {
      expect(await outcome(brasilApi.cptec(1, { baseUrl }))).toMatchObject({
        kind: "upstream",
        message: "brasilApi.cptec: the reply has an unknown shape",
      });
    } finally {
      close();
    }
  });
});
