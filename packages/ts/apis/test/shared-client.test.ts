import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import type { AddressInfo } from "node:net";
import { afterEach, describe, expect, it, vi } from "vitest";
import { retryAfterOf } from "../src/http.js";
import { brasilApi, cep, ibge } from "../src/index.js";

const MIB = 1024 * 1024;

/** The error of a call that must fail. */
async function failure(call: Promise<unknown>): Promise<unknown> {
  try {
    await call;
  } catch (e) {
    return e;
  }
  throw new Error("expected a rejection");
}

/** A loopback server that answers every request with `reply`, and keeps the requests it got. */
async function serve(
  reply: (request: IncomingMessage, response: ServerResponse) => void,
): Promise<{ baseUrl: string; seen: IncomingMessage[]; close: () => void }> {
  const seen: IncomingMessage[] = [];
  const server = createServer((request, response) => {
    seen.push(request);
    reply(request, response);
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

describe("base URL characters (C-NET-2, DEC-349)", () => {
  // U+017F folds to `s` and U+212A to `k` under Unicode case folding: neither is ASCII.
  it.each([
    "https://ſ.example",
    "https://\u212A.example",
    "https://example.ſ/x",
    "https://ex.example/\u212A",
  ])("refuses %o before any request", async (baseUrl) => {
    expect(await failure(ibge.listStates({ baseUrl }))).toMatchObject({
      kind: "invalid_argument",
      field: "baseUrl",
    });
  });

  it("takes the scheme in any ASCII case", async () => {
    const { baseUrl, seen, close } = await serve((_, response) => response.end("[]"));
    try {
      await ibge.listRegions({ baseUrl: baseUrl.replace("http", "HTTP") });
      expect(seen).toHaveLength(1);
    } finally {
      close();
    }
  });
});

describe("Retry-After in seconds (C-NET-3, DEC-343)", () => {
  it("gives whole seconds in TypeScript too", () => {
    expect(retryAfterOf("30")).toBe(30);
  });

  it("gives nothing for a count or a wait above 2 147 483 647 seconds", () => {
    expect(retryAfterOf("2147483647")).toBe(2_147_483_647);
    expect(retryAfterOf("2147483648")).toBeNull();
    expect(retryAfterOf("99999999999999999999")).toBeNull();
    vi.useFakeTimers({ now: Date.parse("2026-11-06T08:49:07Z") });
    try {
      expect(retryAfterOf("Fri, 31 Dec 9999 23:59:59 GMT")).toBeNull();
    } finally {
      vi.useRealTimers();
    }
  });
});

describe("impossible HTTP dates (C-NET-3, DEC-344)", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it.each([
    "Fri, 31 Feb 2026 08:49:37 GMT",
    "Mon, 29 Feb 2026 08:49:37 GMT",
    "Fri, 31 Apr 2026 08:49:37 GMT",
    "Fri, 06 Nov 2026 24:00:00 GMT",
    "Fri, 06 Nov 2026 25:00:00 GMT",
    "Fri, 06 Nov 2026 08:60:00 GMT",
    "Fri, 06 Nov 2026 08:49:60 GMT",
    "Friday, 31-Feb-26 08:49:37 GMT",
    "Fri Feb 31 08:49:37 2026",
    "Fri Nov  6 25:00:00 2026",
  ])("gives nothing for %o", (header) => {
    vi.useFakeTimers({ now: Date.parse("2026-11-06T08:49:07Z") });
    expect(retryAfterOf(header)).toBeNull();
  });

  it("takes 29 February of a leap year", () => {
    vi.useFakeTimers({ now: Date.parse("2024-02-29T08:49:07Z") });
    expect(retryAfterOf("Thu, 29 Feb 2024 08:49:37 GMT")).toBe(30);
  });
});

describe("reply body (C-ERR-2, DEC-340, DEC-341)", () => {
  it("is taken at exactly 10 MiB", async () => {
    const { baseUrl, close } = await serve((_, response) => {
      response.end(`[${" ".repeat(10 * MIB - 2)}]`);
    });
    try {
      expect(await ibge.listRegions({ baseUrl })).toEqual([]);
    } finally {
      close();
    }
  });

  it("is refused above 10 MiB as upstream, with no retry", async () => {
    const { baseUrl, seen, close } = await serve((_, response) => {
      response.end(`[${" ".repeat(10 * MIB - 1)}]`);
    });
    try {
      expect(await failure(ibge.listRegions({ baseUrl }))).toMatchObject({ kind: "upstream" });
      expect(seen).toHaveLength(1);
    } finally {
      close();
    }
  });

  it("is refused when it is not UTF-8, as upstream, with no retry", async () => {
    const body = Buffer.from(
      '[{"id":11,"sigla":"RO","nome":"Ro\xffndonia","regiao":{"id":1,"sigla":"N","nome":"Norte"}}]',
      "latin1",
    );
    const { baseUrl, seen, close } = await serve((_, response) => {
      response.end(body);
    });
    try {
      expect(await failure(ibge.listStates({ baseUrl }))).toMatchObject({ kind: "upstream" });
      expect(seen).toHaveLength(1);
    } finally {
      close();
    }
  });
});

describe("identifiers that are not text (C-NORM-1, C-NORM-8, DEC-342, DEC-345)", () => {
  it.each([null, undefined, 3_550_308, ["3550308"]])(
    "gives invalid_input for %o, before any request",
    async (code) => {
      expect(await failure(ibge.getMunicipality(code as never))).toMatchObject({
        kind: "invalid_input",
        rule: "C-NORM-1",
        field: "code",
      });
    },
  );

  it("gives invalid_input for a lone surrogate", async () => {
    expect(await failure(ibge.getMunicipality("3550308\uD800"))).toMatchObject({
      kind: "invalid_input",
      rule: "C-NORM-1",
      field: "code",
    });
  });

  it("gives the length error first, even when the text is also not valid", async () => {
    expect(await failure(ibge.getMunicipality(`${"1".repeat(256)}\uD800`))).toMatchObject({
      kind: "invalid_input",
      rule: "C-NORM-8",
      field: "code",
    });
  });

  it("gives invalid_input for a CEP that is not text", async () => {
    expect(await failure(cep.getAddressInfo(null as never))).toMatchObject({
      kind: "invalid_input",
      rule: "C-NORM-1",
    });
  });

  it("keeps invalid_argument for a brasilApi value over 256 code points (the brasilApi cases)", async () => {
    expect(await failure(brasilApi.cnpj("1".repeat(257)))).toMatchObject({
      kind: "invalid_argument",
      rule: "C-NORM-8",
    });
  });
});
