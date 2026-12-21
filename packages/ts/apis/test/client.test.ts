import { readFileSync } from "node:fs";
import { createServer, type IncomingMessage } from "node:http";
import type { AddressInfo } from "node:net";
import { describe, expect, it } from "vitest";
import * as pins from "../src/generated/pins.js";
import { VERSION } from "../src/http.js";
import { bcbSgs, BrasilInterfaceApiError, ibge } from "../src/index.js";

/** The error of a call that must fail. */
async function failure(call: Promise<unknown>): Promise<unknown> {
  try {
    await call;
  } catch (e) {
    return e;
  }
  throw new Error("expected a rejection");
}

/** Runs `call` against a server that answers every request with `body`, and gives the requests. */
async function requestsOf(
  body: string,
  call: (baseUrl: string) => Promise<unknown>,
): Promise<IncomingMessage[]> {
  const seen: IncomingMessage[] = [];
  const server = createServer((request, response) => {
    seen.push(request);
    response.end(body);
  });
  await new Promise<void>((resolve) => {
    server.listen(0, "127.0.0.1", resolve);
  });
  const { port } = server.address() as AddressInfo;
  await call(`http://127.0.0.1:${port}`);
  server.close();
  return seen;
}

describe("client options", () => {
  it.each([
    { baseUrl: 1 },
    { baseUrl: "https://" },
    { baseUrl: "https:host" },
    { baseUrl: "https:///host" },
    { baseUrl: "https://host:x" },
    { baseUrl: "see https://host" },
    { userAgent: null },
    { timeout: 1.5 },
    { timeout: "10" },
    { timeout: Number.POSITIVE_INFINITY },
  ])("refuses %o before any request", async (options) => {
    expect(await failure(ibge.listStates(options as never))).toMatchObject({
      name: "BrasilInterfaceApiError",
      kind: "invalid_argument",
      function: "ibge.listStates",
      retryAfter: null,
    });
  });

  it("sends the default user agent, or the caller's", async () => {
    const [first] = await requestsOf("[]", (baseUrl) => ibge.listRegions({ baseUrl }));
    expect(first?.headers["user-agent"]).toBe(`brasil-interface/${VERSION}`);
    const [second] = await requestsOf("[]", (baseUrl) =>
      ibge.listRegions({ baseUrl, userAgent: "app/1" }),
    );
    expect(second?.headers["user-agent"]).toBe("app/1");
  });

  it("accepts a timeout longer than a Node timer", async () => {
    const seen = await requestsOf("[]", (baseUrl) =>
      ibge.listRegions({ baseUrl, timeout: Number.MAX_SAFE_INTEGER }),
    );
    expect(seen).toHaveLength(1);
  });
});

describe("package", () => {
  it("exports the clients, the error type and the version of package.json", () => {
    const manifest = readFileSync(new URL("../package.json", import.meta.url), "utf8");
    expect(JSON.parse(manifest)).toMatchObject({ version: VERSION });
    expect(pins.pinBcbSgsGetSeries).toBe(bcbSgs.getSeries);
    expect(pins.pinIbgeGetCnae).toBe(ibge.getCnae);
    expect(new BrasilInterfaceApiError("auth", "f", "m")).toBeInstanceOf(Error);
  });
});
