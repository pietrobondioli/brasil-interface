import { readdirSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { pinCpfIsValid } from "../src/generated/pins/cpf.js";
import { cpf } from "../src/index.js";

/** Every generated pins module of a package: one per domain, so the test needs no list of domains. */
async function pinModules(dir: URL): Promise<Record<string, unknown>[]> {
  const files = readdirSync(dir).filter((f) => f.endsWith(".ts"));
  return await Promise.all(
    files.map(async (f) => (await import(new URL(f, dir).href)) as Record<string, unknown>),
  );
}

describe("generated pins", () => {
  it("bind each pinned signature to the library function", async () => {
    const core = await pinModules(new URL("../src/generated/pins/", import.meta.url));
    const apis = await pinModules(new URL("../apis/src/generated/pins/", import.meta.url));
    const values = [...core, ...apis].flatMap((m) => Object.values(m));
    expect(pinCpfIsValid).toBe(cpf.isValid);
    expect(values.length).toBeGreaterThan(0);
    expect(values.every((v) => v !== undefined)).toBe(true);
  });
});
