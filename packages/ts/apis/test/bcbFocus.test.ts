import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { describe, expect, it } from "vitest";
import * as bcbFocus from "../src/domains/bcbFocus.js";

/** A loopback server that answers `[]` and keeps the paths it got. */
async function serve(): Promise<{ baseUrl: string; seen: string[]; close: () => void }> {
  const seen: string[] = [];
  const server = createServer((request, response) => {
    seen.push(request.url ?? "");
    response.writeHead(200, { "content-type": "application/json" });
    response.end('{"value":[]}');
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

describe("bcbFocus indicator in the query (bcbFocus.R2)", () => {
  it("sends letters and digits as they are", async () => {
    const { baseUrl, seen, close } = await serve();
    try {
      await bcbFocus.getExpectations("IPCA", { baseUrl });
      expect(seen[0]).toContain("$filter=Indicador%20eq%20%27IPCA%27");
    } finally {
      close();
    }
  });

  it("writes an asterisk as %2A in upper case", async () => {
    const { baseUrl, seen, close } = await serve();
    try {
      await bcbFocus.getExpectations("A*B", { baseUrl });
      expect(seen[0]).toContain("%27A%2AB%27");
    } finally {
      close();
    }
  });
});
