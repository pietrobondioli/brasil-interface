// Every case of the network domains through respond(), the same handler the eval program uses, against
// the replay server and compared the way tools/conformance/run.py compares.
import { readFileSync } from "node:fs";
import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";
import { respond } from "../src/respond.js";
import { Replay, repoRoot } from "./replay.js";

interface Case {
  id: string;
  fn: string;
  args: unknown[];
  options?: { baseUrl?: string };
  fixture: string;
  expect: { returns?: unknown; error?: { kind: string; retryAfter?: number | null } };
}

const FILES = [
  ...["bcbFocus", "bcbPtax", "bcbSgs", "brasilApi", "cep.apis", "ibge"].map(
    (stem) => `spec/cases/${stem}.json`,
  ),
  ...["bcbFocus", "bcbPtax", "bcbSgs", "brasilApi", "cep", "ibge"].map(
    (stem) => `tools/replay/cases/${stem}.json`,
  ),
];
const cases = FILES.flatMap(
  (f) => (JSON.parse(readFileSync(new URL(f, repoRoot()), "utf8")) as { cases: Case[] }).cases,
);
/** Retries sleep 3 seconds, and the timeout case waits 3 more. */
const SLOWEST = 20_000;

const NOT_EMPTY = /./u;
const RULE = /^(?:[a-z][A-Za-z0-9]*\.R\d+|C-[A-Z]+-\d+)$/u;

/** The response run.py accepts. A Retry-After date is read a moment after the server wrote it. */
function wanted(c: Case): unknown {
  if (c.expect.error === undefined) {
    return { returns: c.expect.returns };
  }
  const { kind, retryAfter } = c.expect.error;
  const wait =
    typeof retryAfter === "number" ? expect.closeTo(retryAfter, -Math.log10(4)) : undefined;
  const field: unknown = kind.startsWith("invalid_") ? expect.stringMatching(NOT_EMPTY) : null;
  const message: unknown = expect.stringMatching(new RegExp(`^${c.fn}: .`, "u"));
  return {
    error: {
      kind,
      function: c.fn,
      message,
      rule: expect.stringMatching(RULE),
      field,
      retryAfter: wait as unknown,
    },
  };
}

/** A response as it is compared: `retryAfter` counts only when the case names it. */
function compared(c: Case, response: unknown): unknown {
  const { error } = response as { error?: Record<string, unknown> };
  if (error === undefined) {
    return response;
  }
  const { retryAfter } = error;
  const named = c.expect.error?.retryAfter !== undefined;
  return { error: { ...error, retryAfter: named ? retryAfter : undefined } };
}

let replay: Replay;
beforeAll(async () => {
  replay = await Replay.start();
});
afterAll(() => {
  replay.stop();
});

describe.concurrent("conformance cases", () => {
  it.each(cases.map((c) => [c.id, c] as const))(
    "%s",
    async (_id, c) => {
      const key = `${c.id}/${c.fn.split(".")[0]}/${c.fixture}`;
      const slash = String(c.options?.baseUrl).endsWith("/") ? "/" : "";
      const baseUrl = `${replay.url}/${key}${slash}`;
      // A case that must send no request keeps a baseUrl of its own.
      const own = c.fixture === "sem-requisicao" ? c.options : {};
      const options = { ...c.options, baseUrl, ...own };
      const got = await respond(JSON.stringify({ fn: c.fn, args: c.args, options }));
      const unmet = await fetch(`${replay.url}/_check/${key}`);
      expect(compared(c, got)).toEqual(wanted(c));
      expect(await unmet.text()).toBe("");
    },
    SLOWEST,
  );
});

describe("respond", () => {
  it("reports an unknown function and any other failure as a crash", async () => {
    expect(await respond(JSON.stringify({ fn: "ibge.nope" }))).toEqual({
      crash: "unknown function: ibge.nope",
    });
    expect(await respond("not json")).toEqual({ crash: expect.stringContaining("SyntaxError") });
  });

  it("refuses more arguments than the function takes", async () => {
    expect(await respond(JSON.stringify({ fn: "ibge.listStates", args: ["x"] }))).toEqual({
      refused: "ibge.listStates takes 0 arguments, got 1",
    });
  });

  it("defaults missing args and options", async () => {
    expect(await respond(JSON.stringify({ fn: "bcbSgs.getSeries" }))).toEqual({
      error: {
        kind: "invalid_argument",
        function: "bcbSgs.getSeries",
        message: "bcbSgs.getSeries: code must be 1 or more",
        rule: "bcbSgs.R1",
        field: "code",
      },
    });
  });

  it.each([
    [[], "options"],
    ["x", "options"],
    [1, "options"],
    [true, "options"],
    [false, "options"],
    [{ timeout: "1" }, "timeout"],
    [{ baseUrl: 1 }, "baseUrl"],
    [{ userAgent: 1 }, "userAgent"],
  ])("refuses the options %o, naming %s, with no request", async (options, field) => {
    const request = vi.spyOn(globalThis, "fetch");
    const line = JSON.stringify({ fn: "ibge.listStates", options });
    expect(await respond(line)).toMatchObject({ error: { kind: "invalid_argument", field } });
    expect(request).not.toHaveBeenCalled();
    request.mockRestore();
  });
});
