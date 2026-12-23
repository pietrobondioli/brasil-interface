import { describe, expect, it } from "vitest";
import { municipality } from "../src/index.js";
import { respond } from "../src/respond.js";

describe("municipality.list", () => {
  it("lists the 5,571 municipalities in code order (municipality.R10)", () => {
    const all = municipality.list();
    expect(all).toHaveLength(5571);
    expect(all[0]).toEqual({ code: "1100015", name: "Alta Floresta D'Oeste", uf: "RO" });
    expect(all.at(-1)).toEqual({ code: "5300108", name: "Brasília", uf: "DF" });
  });

  it("is the same list through the eval program's registry", () => {
    const got = respond(JSON.stringify({ fn: "municipality.list", args: [], options: {} }));
    expect(got).toMatchObject({ returns: expect.any(Array) });
    expect((got as { returns: unknown[] }).returns).toHaveLength(5571);
  });
});
