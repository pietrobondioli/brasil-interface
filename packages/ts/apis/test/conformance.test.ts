// Every case of the network domains through respond(), the same handler the eval program uses, against
// the replay server and compared the way tools/conformance/run.py compares.
import { readFileSync } from "node:fs";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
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

const FILES = ["spec/cases", "tools/replay/cases"].flatMap((dir) =>
  ["bcbSgs", "ibge"].map((domain) => `${dir}/${domain}.json`),
);
const cases = FILES.flatMap(
  (f) => (JSON.parse(readFileSync(new URL(f, repoRoot()), "utf8")) as { cases: Case[] }).cases,
);
/** Retries sleep 3 seconds, and the timeout case waits 3 more. */
const SLOWEST = 20_000;

/** The response run.py accepts. A Retry-After date is read a moment after the server wrote it. */
function wanted(c: Case): unknown {
  if (c.expect.error === undefined) {
    return { returns: c.expect.returns };
  }
  const { kind, retryAfter } = c.expect.error;
  if (retryAfter === undefined) {
    return { error: expect.objectContaining({ kind, function: c.fn }) as unknown };
  }
  const wait =
    retryAfter === null ? {} : { retryAfter: expect.closeTo(retryAfter, -Math.log10(4)) as number };
  return { error: { kind, function: c.fn, ...wait } };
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
      expect(got).toEqual(wanted(c));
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

  it("defaults missing args and options", async () => {
    expect(await respond(JSON.stringify({ fn: "bcbSgs.getSeries" }))).toEqual({
      error: { kind: "invalid_argument", function: "bcbSgs.getSeries" },
    });
  });
});
