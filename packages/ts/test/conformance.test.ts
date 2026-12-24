// Every spec case through respond(), the same handler the eval program uses, compared the way
// tools/conformance/run.py compares. Property cases stay with the shared runner.
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { describe, expect, it, vi } from "vitest";
import { respond } from "../src/respond.js";

interface CaseFile {
  package: string;
  cases: Case[];
}

interface Case {
  id: string;
  fn: string;
  args: unknown[];
  options?: unknown;
  expect: { returns?: unknown; error?: { kind: string }; matches?: string; property?: unknown };
}

/** spec/cases/ in the nearest ancestor that has it (Stryker runs tests from a sandbox copy). */
function casesDir(): URL {
  for (let dir = new URL("./", import.meta.url); dir.pathname !== "/"; dir = new URL("../", dir)) {
    const cases = new URL("spec/cases/", dir);
    if (existsSync(cases)) {
      return cases;
    }
  }
  throw new Error("spec/cases/ not found above the test file");
}

const DIR = casesDir();
const cases: Case[] = readdirSync(DIR)
  .filter((f) => f.endsWith(".json"))
  .map((f) => JSON.parse(readFileSync(new URL(f, DIR), "utf8")) as CaseFile)
  .flatMap((f) => (f.package === "core" ? f.cases : []))
  .filter((c) => c.expect.property === undefined);

const NOT_EMPTY = /./u;
const RULE = /^(?:[a-z][A-Za-z0-9]*\.R\d+|C-[A-Z]+-\d+)$/u;

/** The response run.py accepts for a case. */
function wanted(c: Case): unknown {
  if (c.expect.error !== undefined) {
    const { kind } = c.expect.error;
    const field: unknown = kind === "invalid_argument" ? expect.stringMatching(NOT_EMPTY) : null;
    const message: unknown = expect.stringMatching(new RegExp(`^${c.fn}: .`, "u"));
    return { error: { kind, function: c.fn, message, rule: expect.stringMatching(RULE), field } };
  }
  if (c.expect.matches !== undefined) {
    return { returns: expect.stringMatching(new RegExp(`^(?:${c.expect.matches})$`, "u")) };
  }
  return { returns: c.expect.returns };
}

describe("conformance cases", () => {
  it.each(cases.map((c) => [c.id, c] as const))("%s", (_id, c) => {
    const got = respond(JSON.stringify({ fn: c.fn, args: c.args, options: c.options ?? {} }));
    expect(got).toEqual(wanted(c));
  });

  it("defaults missing args and options", () => {
    expect(respond(JSON.stringify({ fn: "cpf.isValid", args: ["72424561770"] }))).toEqual({
      returns: true,
    });
    expect(respond(JSON.stringify({ fn: "cpf.generate" }))).toEqual({
      returns: expect.any(String),
    });
    expect(respond(JSON.stringify({ fn: "suframa.generate" }))).toEqual({
      returns: expect.any(String),
    });
  });

  it("refuses more arguments than the function takes", () => {
    expect(respond(JSON.stringify({ fn: "cpf.isValid", args: ["72424561770", "x"] }))).toEqual({
      refused: "cpf.isValid takes 1 arguments, got 2",
    });
  });

  it("reports an unknown function and any non-library failure as a crash", () => {
    expect(respond(JSON.stringify({ fn: "nope.fn" }))).toEqual({
      crash: "unknown function: nope.fn",
    });
    expect(respond("not json")).toEqual({ crash: expect.stringContaining("SyntaxError") });
    const noStack = new Error("no stack");
    Object.defineProperty(noStack, "stack", { value: undefined });
    vi.spyOn(JSON, "parse").mockImplementationOnce(() => {
      throw noStack;
    });
    expect(respond("{}")).toEqual({ crash: "Error: no stack" });
  });
});
