import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { describe, expect, it } from "vitest";
import * as bcbSgs from "../src/domains/bcbSgs.js";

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

describe("bcbSgs windows of ten years (bcbSgs.R3)", () => {
  it("asks once for a range of exactly ten years", async () => {
    const { baseUrl, seen, close } = await serve(200, "[]");
    try {
      await bcbSgs.getSeries(1, "2000-01-01", "2009-12-31", { baseUrl });
      expect(seen).toHaveLength(1);
    } finally {
      close();
    }
  });

  it("asks again for the days after a ten-year window", async () => {
    const { baseUrl, seen, close } = await serve(200, "[]");
    try {
      await bcbSgs.getSeries(1, "2000-01-01", "2010-01-01", { baseUrl });
      expect(seen).toHaveLength(2);
    } finally {
      close();
    }
  });
});

describe("bcbSgs reply that means no series (bcbSgs.R6, R7)", () => {
  it("is not_found for a 404 with no erro object", async () => {
    const { baseUrl, close } = await serve(404, "{}");
    try {
      expect(
        await outcome(bcbSgs.getSeries(1, "2024-01-01", "2024-01-02", { baseUrl })),
      ).toMatchObject({ kind: "not_found", rule: "bcbSgs.R7" });
    } finally {
      close();
    }
  });

  it("is not_found for a 404 whose erro is a list, not an object", async () => {
    const { baseUrl, close } = await serve(404, '{"erro":[]}');
    try {
      expect(
        await outcome(bcbSgs.getSeries(1, "2024-01-01", "2024-01-02", { baseUrl })),
      ).toMatchObject({ kind: "not_found", rule: "bcbSgs.R7" });
    } finally {
      close();
    }
  });
});

describe("bcbSgs names its function (bcbSgs.R1)", () => {
  it("names bcbSgs.getSeries when the code is not 1 or more", async () => {
    expect(await outcome(bcbSgs.getSeries(0, "2024-01-01", "2024-01-02"))).toMatchObject({
      kind: "invalid_argument",
      rule: "bcbSgs.R1",
      message: "bcbSgs.getSeries: code must be 1 or more",
    });
  });
});

describe("bcbSgs options (C-OPT-1)", () => {
  it("refuses a baseUrl that is not a web address, before any request", async () => {
    expect(
      await outcome(bcbSgs.getSeries(1, "2024-01-01", "2024-01-02", { baseUrl: "ftp://bcb.test" })),
    ).toMatchObject({ kind: "invalid_argument", field: "baseUrl" });
  });
});

describe("bcbSgs start date that is not text (C-NORM-1)", () => {
  it("refuses it as invalid_input for startDate, with no request", async () => {
    expect(await outcome(bcbSgs.getSeries(1, Symbol("x") as never, "2024-01-02"))).toMatchObject({
      kind: "invalid_input",
      field: "startDate",
    });
  });
});
