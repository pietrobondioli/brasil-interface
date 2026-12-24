import { afterEach, describe, expect, it, vi } from "vitest";
import * as cep from "../src/domains/cep.js";

/** Stubs fetch with one answer for every call, and returns the URLs asked for. */
function answer(status: number, body: string): string[] {
  const urls: string[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn((url: string) => {
      urls.push(url);
      return Promise.resolve(
        new Response(body, { status, headers: { "content-type": "application/json" } }),
      );
    }),
  );
  return urls;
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

const VIA_CEP_SE = JSON.stringify({
  cep: "01001-000",
  uf: "SP",
  localidade: "São Paulo",
  bairro: "Sé",
  logradouro: "Praça da Sé",
});
const BRASIL_SE = JSON.stringify({
  cep: "01001000",
  state: "SP",
  city: "São Paulo",
  neighborhood: "Sé",
  street: "Praça da Sé",
});
const SE = {
  cep: "01001000",
  uf: "SP",
  city: "São Paulo",
  neighborhood: "Sé",
  street: "Praça da Sé",
};

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("the providers of getAddressInfo (cep.R25, DEC-158)", () => {
  it("asks ViaCEP by default, and reads its fields", async () => {
    const urls = answer(200, VIA_CEP_SE);
    expect(await cep.getAddressInfo("01001-000")).toEqual(SE);
    expect(urls).toEqual(["https://viacep.com.br/ws/01001000/json/"]);
  });

  it("asks ViaCEP when the provider is named", async () => {
    const urls = answer(200, VIA_CEP_SE);
    await cep.getAddressInfo("01001000", { provider: "viaCep" });
    expect(urls).toEqual(["https://viacep.com.br/ws/01001000/json/"]);
  });

  it("asks BrasilAPI when it is named, and reads its fields", async () => {
    const urls = answer(200, BRASIL_SE);
    expect(await cep.getAddressInfo("01001000", { provider: "brasilApi" })).toEqual(SE);
    expect(urls).toEqual(["https://brasilapi.com.br/api/cep/v2/01001000"]);
  });

  it("refuses options that are not an object, naming the function", async () => {
    expect(await outcome(cep.getAddressInfo("01001000", "x" as never))).toMatchObject({
      kind: "invalid_argument",
      rule: "C-OPT-1",
      message: "cep.getAddressInfo: options must be an object",
    });
  });

  it.each(["1234567890", "12345678X"])(
    "refuses the ViaCEP cep %s, which is not eight digits, as upstream",
    async (replyCep) => {
      answer(
        200,
        JSON.stringify({ cep: replyCep, uf: "SP", localidade: "x", bairro: "", logradouro: "" }),
      );
      expect(await outcome(cep.getAddressInfo("01001000"))).toMatchObject({ kind: "upstream" });
    },
  );

  it("gives null when ViaCEP says erro, as a string or a boolean", async () => {
    answer(200, JSON.stringify({ erro: "true" }));
    expect(await cep.getAddressInfo("01001000")).toBeNull();
    answer(200, JSON.stringify({ erro: true }));
    expect(await cep.getAddressInfo("01001000")).toBeNull();
  });

  it("reads an address when erro is false", async () => {
    answer(200, JSON.stringify({ ...JSON.parse(VIA_CEP_SE), erro: false }));
    expect(await cep.getAddressInfo("01001000")).toEqual(SE);
  });

  it.each(["null", '"x"'])("refuses a ViaCEP body of %s as upstream", async (body) => {
    answer(200, body);
    expect(await outcome(cep.getAddressInfo("01001000"))).toMatchObject({ kind: "upstream" });
  });
});

describe("the text of a search term (cep.R13, C-NORM-1)", () => {
  it.each([5, null])(
    "refuses the city %o as invalid_input, C-NORM-1, before any request",
    async (city) => {
      const urls = answer(200, "[]");
      expect(await outcome(cep.getInfoByAddress("SP", city as never, "Paulista"))).toMatchObject({
        kind: "invalid_input",
        rule: "C-NORM-1",
        field: "city",
        message: "cep.getInfoByAddress: city is not valid text",
      });
      expect(urls).toHaveLength(0);
    },
  );

  it("refuses a city with a lone surrogate as C-NORM-1", async () => {
    expect(await outcome(cep.getInfoByAddress("SP", "São\ud800Paulo", "Paulista"))).toMatchObject({
      kind: "invalid_input",
      rule: "C-NORM-1",
      field: "city",
    });
  });

  it("names a term over 256 code points in its message", async () => {
    expect(await outcome(cep.getInfoByAddress("SP", "a".repeat(257), "Paulista"))).toMatchObject({
      kind: "invalid_input",
      rule: "cep.R13",
      message: "cep.getInfoByAddress: city is over 256 code points",
    });
  });
});
