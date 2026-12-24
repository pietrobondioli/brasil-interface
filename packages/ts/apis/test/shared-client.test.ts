import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import type { AddressInfo } from "node:net";
import { afterEach, describe, expect, it, vi } from "vitest";
import { retryAfterOf } from "../src/http.js";
import { bcbFocus, bcbPtax, brasilApi, cep, ibge } from "../src/index.js";

const MIB = 1024 * 1024;
const PORT_AT_END = /:(\d+)$/u;
const IPV6_BASE = /^http:\/\/\[::1\]:\d+$/u;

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
  host = "127.0.0.1",
): Promise<{ baseUrl: string; seen: IncomingMessage[]; close: () => void }> {
  const seen: IncomingMessage[] = [];
  const server = createServer((request, response) => {
    seen.push(request);
    reply(request, response);
  });
  await new Promise<void>((resolve) => {
    server.listen(0, host, resolve);
  });
  const { port } = server.address() as AddressInfo;
  return {
    baseUrl: host.includes(":") ? `http://[${host}]:${port}` : `http://${host}:${port}`,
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

  it("rounds a date's wait up to a whole second", () => {
    vi.useFakeTimers({ now: Date.parse("2026-11-06T08:49:07.700Z") });
    try {
      expect(retryAfterOf("Fri, 06 Nov 2026 08:49:37 GMT")).toBe(30);
    } finally {
      vi.useRealTimers();
    }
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
    "Sun, 01 Jan 0000 00:00:00 GMT",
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
  it("is taken at exactly 32 MiB", async () => {
    const { baseUrl, close } = await serve((_, response) => {
      response.end(`[${" ".repeat(32 * MIB - 2)}]`);
    });
    try {
      expect(await ibge.listRegions({ baseUrl })).toEqual([]);
    } finally {
      close();
    }
  });

  it("returns a valid 11 MiB reply in full", async () => {
    const { baseUrl, close } = await serve((_, response) => {
      response.end(`[${" ".repeat(11 * MIB)}]`);
    });
    try {
      expect(await ibge.listRegions({ baseUrl })).toEqual([]);
    } finally {
      close();
    }
  });

  it("is refused one byte over 32 MiB as upstream, with no retry", async () => {
    const { baseUrl, seen, close } = await serve((_, response) => {
      response.end(`[${" ".repeat(32 * MIB - 1)}]`);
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
      kind: "invalid_argument",
      rule: "ibge.R2",
      field: "code",
    });
  });

  it("gives invalid_argument for a code of 257 characters (the malformed kind of code, DEC-345)", async () => {
    expect(await failure(ibge.getMunicipality("1".repeat(257)))).toMatchObject({
      kind: "invalid_argument",
      rule: "ibge.R2",
      field: "code",
    });
  });

  it("gives invalid_argument for a bcbPtax currency of 257 characters (DEC-345)", async () => {
    expect(await failure(bcbPtax.getRate("A".repeat(257), "2026-12-01"))).toMatchObject({
      kind: "invalid_argument",
      rule: "bcbPtax.R1",
      field: "currency",
    });
  });

  it("gives invalid_argument for a bcbFocus indicator of 257 characters (DEC-345)", async () => {
    expect(await failure(bcbFocus.getExpectations("a".repeat(257)))).toMatchObject({
      kind: "invalid_argument",
      rule: "bcbFocus.R1",
      field: "indicator",
    });
  });

  it("gives invalid_input for a cep city of 257 characters (its short value is invalid_input too, DEC-345)", async () => {
    const { baseUrl, seen, close } = await serve((_request, response) => response.end("[]"));
    try {
      expect(
        await failure(cep.getInfoByAddress("SP", "a".repeat(257), "Paulista", { baseUrl })),
      ).toMatchObject({ kind: "invalid_input", rule: "cep.R13", field: "city" });
      expect(seen).toHaveLength(0);
    } finally {
      close();
    }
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
      rule: "brasilApi.R3",
    });
  });
});

describe("base URL that names another host or carries user info (C-NET-2, DEC-348, DEC-350)", () => {
  // Each one is refused before any request, and the message never shows the user info.
  it.each([
    ["user info", (base: string) => base.replace("http://", "http://someone:secret-pass@")],
    ["an empty user info", (base: string) => base.replace("http://", "http://@")],
    ["a backslash", (base: string) => `${base}\\@127.0.0.2:1`],
    ["a dot segment", (base: string) => `${base}/a/../b`],
    ["a single dot segment", (base: string) => `${base}/./b`],
    ["an empty port", (base: string) => `${base}:`],
    ["a port with a leading zero", (base: string) => base.replace(PORT_AT_END, ":0$1")],
    ["an IPv6 zone id", () => "http://[fe80::1%25eth0]:8080"],
    ["a bracketed host that is no IPv6 address", () => "http://[abc]:80"],
    ["text after an IPv6 literal", () => "http://[::1]x:80"],
  ])("refuses %s as invalid_argument, with no request", async (_, make) => {
    const { baseUrl, seen, close } = await serve((_request, response) => response.end("[]"));
    try {
      const error = await failure(ibge.listRegions({ baseUrl: make(baseUrl) }));
      expect(error).toMatchObject({ kind: "invalid_argument", field: "baseUrl" });
      expect(
        JSON.stringify({ message: (error as Error).message, cause: String(error) }),
      ).not.toContain("secret-pass");
      expect(seen).toHaveLength(0);
    } finally {
      close();
    }
  });

  it("takes an IPv6 literal in brackets and connects to it (DEC-350)", async () => {
    const { baseUrl, seen, close } = await serve((_request, response) => response.end("[]"), "::1");
    try {
      expect(baseUrl).toMatch(IPV6_BASE);
      expect(await ibge.listRegions({ baseUrl })).toEqual([]);
      expect(seen).toHaveLength(1);
    } finally {
      close();
    }
  });
});

describe("a cut body is network, never a value (DEC-340)", () => {
  it("is network when the body is shorter than Content-Length, after the GET retries", async () => {
    const { baseUrl, seen, close } = await serve((_request, response) => {
      response.writeHead(200, { "content-length": "100" });
      response.write("[1,2");
      response.socket?.destroy();
    });
    try {
      expect(await failure(ibge.listRegions({ baseUrl }))).toMatchObject({ kind: "network" });
      expect(seen).toHaveLength(3);
    } finally {
      close();
    }
  }, 15_000);

  it("is network when a chunked body has no last chunk", async () => {
    const { baseUrl, close } = await serve((_request, response) => {
      response.writeHead(200, { "transfer-encoding": "chunked" });
      response.write("[1,2");
      response.socket?.destroy();
    });
    try {
      expect(await failure(ibge.listRegions({ baseUrl }))).toMatchObject({ kind: "network" });
    } finally {
      close();
    }
  }, 15_000);
});

describe("an error reply's status decides once its headers are in (DEC-340)", () => {
  it("gives rate_limited for a 429 whose body stalls, after one request", async () => {
    const { baseUrl, seen, close } = await serve((_request, response) => {
      response.writeHead(429, { "retry-after": "7", "content-length": "100" });
      response.write("x");
    });
    try {
      const started = Date.now();
      expect(await failure(ibge.listRegions({ baseUrl, timeout: 3000 }))).toMatchObject({
        kind: "rate_limited",
        retryAfter: 7,
      });
      expect(Date.now() - started).toBeLessThan(1500);
      expect(seen).toHaveLength(1);
    } finally {
      close();
    }
  });

  it("closes the connection of a 429 body it does not read", async () => {
    const hangUp: { done?: () => void } = {};
    const gone = new Promise<void>((resolve) => {
      hangUp.done = resolve;
    });
    const { baseUrl, close } = await serve((_request, response) => {
      response.on("close", () => hangUp.done?.());
      response.writeHead(429, { "retry-after": "7", "content-length": "100" });
      response.write("x");
    });
    try {
      const started = Date.now();
      expect(await failure(ibge.listRegions({ baseUrl, timeout: 3000 }))).toMatchObject({
        kind: "rate_limited",
      });
      await gone;
      expect(Date.now() - started).toBeLessThan(1500);
    } finally {
      close();
    }
  });

  it("gives upstream for a 500 whose body stalls, after one request", async () => {
    const { baseUrl, seen, close } = await serve((_request, response) => {
      response.writeHead(500, { "content-length": "100" });
      response.write("x");
    });
    try {
      const started = Date.now();
      expect(await failure(ibge.listRegions({ baseUrl, timeout: 3000 }))).toMatchObject({
        kind: "upstream",
      });
      expect(Date.now() - started).toBeLessThan(1500);
      expect(seen).toHaveLength(1);
    } finally {
      close();
    }
  });
});

describe("Retry-After given twice (C-NET-3, DEC-343)", () => {
  it("gives no retryAfter", async () => {
    const { baseUrl, close } = await serve((_request, response) => {
      response.writeHead(429, ["Retry-After", "5", "Retry-After", "9"]);
      response.end();
    });
    try {
      expect(await failure(ibge.listRegions({ baseUrl }))).toMatchObject({
        kind: "rate_limited",
        retryAfter: null,
      });
    } finally {
      close();
    }
  });
});

describe("a byte order mark is kept, so the body is upstream (DEC-341)", () => {
  it("is upstream for a 2xx body that starts with a byte order mark", async () => {
    const { baseUrl, close } = await serve((_request, response) => {
      response.end(Buffer.from("\uFEFF[]", "utf8"));
    });
    try {
      expect(await failure(ibge.listRegions({ baseUrl }))).toMatchObject({ kind: "upstream" });
    } finally {
      close();
    }
  });
});

describe("the request and the status it reads (C-ERR-2, C-NET-3, DEC-340)", () => {
  it("asks for JSON in the Accept header", async () => {
    const { baseUrl, seen, close } = await serve((_request, response) => response.end("[]"));
    try {
      await ibge.listRegions({ baseUrl });
      expect(seen[0]?.headers.accept).toBe("application/json");
    } finally {
      close();
    }
  });

  it.each([300, 304, 500])(
    "gives upstream for HTTP %i, named in the message, with one request",
    async (status) => {
      const { baseUrl, seen, close } = await serve((_request, response) => {
        response.writeHead(status);
        response.end();
      });
      try {
        expect(await failure(ibge.listRegions({ baseUrl }))).toMatchObject({
          kind: "upstream",
          message: `ibge.listRegions: HTTP ${status}`,
        });
        expect(seen).toHaveLength(1);
      } finally {
        close();
      }
    },
  );

  it("does not read the body of a 300 that stalls, so it is upstream at once", async () => {
    const { baseUrl, seen, close } = await serve((_request, response) => {
      response.writeHead(300, { "content-length": "100" });
      response.write("x");
    });
    try {
      const started = Date.now();
      expect(await failure(ibge.listRegions({ baseUrl, timeout: 3000 }))).toMatchObject({
        kind: "upstream",
      });
      expect(Date.now() - started).toBeLessThan(1500);
      expect(seen).toHaveLength(1);
    } finally {
      close();
    }
  });

  it("gives upstream, not network, for a 2xx with no body at all", async () => {
    const { baseUrl, seen, close } = await serve((_request, response) => {
      response.writeHead(204);
      response.end();
    });
    try {
      expect(await failure(ibge.listRegions({ baseUrl }))).toMatchObject({ kind: "upstream" });
      expect(seen).toHaveLength(1);
    } finally {
      close();
    }
  });

  it("names the UTF-8 failure in its message", async () => {
    const body = Buffer.from('[{"id":11,"sigla":"RO","nome":"Ro\xffn"}]', "latin1");
    const { baseUrl, close } = await serve((_request, response) => {
      response.end(body);
    });
    try {
      expect(await failure(ibge.listStates({ baseUrl }))).toMatchObject({
        kind: "upstream",
        message: "ibge.listStates: the reply is not UTF-8",
      });
    } finally {
      close();
    }
  });
});
