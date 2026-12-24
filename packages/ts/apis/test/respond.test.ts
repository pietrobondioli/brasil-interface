import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { describe, expect, it } from "vitest";
import { respond } from "../src/respond.js";

describe("respond options", () => {
  it("takes null options as no options, so a bad argument is an error reply, not a crash", async () => {
    expect(
      await respond(JSON.stringify({ fn: "bcbFocus.getExpectations", args: [""], options: null })),
    ).toMatchObject({ error: { kind: "invalid_argument" } });
  });

  it("gives a timeout that is not a number to the client, which refuses it before any request", async () => {
    expect(
      await respond(
        JSON.stringify({
          fn: "bcbFocus.getExpectations",
          args: ["IPCA"],
          options: { timeout: "5", baseUrl: "http://127.0.0.1:1" },
        }),
      ),
    ).toMatchObject({ error: { kind: "invalid_argument", field: "timeout" } });
  });

  it("reads a numeric timeout as seconds: a 0.2 s reply is not a timeout at 1", async () => {
    const server = createServer((_request, response) => {
      setTimeout(() => {
        response.writeHead(200, { "content-type": "application/json" });
        response.end('{"value":[]}');
      }, 200);
    });
    await new Promise<void>((resolve) => {
      server.listen(0, "127.0.0.1", resolve);
    });
    const { port } = server.address() as AddressInfo;
    try {
      expect(
        await respond(
          JSON.stringify({
            fn: "bcbFocus.getExpectations",
            args: ["IPCA"],
            options: { timeout: 1, baseUrl: `http://127.0.0.1:${port}` },
          }),
        ),
      ).toMatchObject({ returns: [] });
    } finally {
      server.close();
      server.closeAllConnections();
    }
  });
});
