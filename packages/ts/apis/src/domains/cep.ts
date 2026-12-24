import { badArgument, badInput } from "../errors.js";
import { type Client, type ClientOptions, clientOf, getJson, recordOr404 } from "../http.js";
import { Item, listOf, mismatch } from "../reply.js";
import { textOf, trimmed, ufOf, withinCap, wellFormed } from "../text.js";

/** A Brazilian address by CEP (ViaCEP or BrasilAPI). Only the fields both providers give (DEC-159). */
export interface CepAddress {
  /** The CEP, eight digits, no hyphen. */
  readonly cep: string;
  /** The UF, e.g. `"SP"`. */
  readonly uf: string;
  readonly city: string;
  /** Empty text when the provider has none. */
  readonly neighborhood: string;
  /** Empty text when the provider has none. */
  readonly street: string;
}

/** Options of `getAddressInfo`: the provider, and the client options of that provider (DEC-158). */
export interface GetAddressInfoOptions extends ClientOptions {
  /** `viaCep` (default) or `brasilApi`. */
  provider?: "viaCep" | "brasilApi";
}

const VIA_CEP = "https://viacep.com.br";
const BRASIL_API = "https://brasilapi.com.br";
const SEPARATORS = /[.\- ]/gu;
const DASH = /-/u;
const EIGHT_DIGITS = /^[0-9]{8}$/u;
/** The shortest city or street that a search takes (cep.R13). */
const MIN_SEARCH = 3;
const SYMBOL = /[^0-9A-Za-z]/u; // cep.R2: anything but an ASCII letter or digit (separators are gone)
const LETTER = /[A-Za-z]/u; // cep.R3

/** The CEP once trimmed and without its separators, or `invalid_input` (cep.R9). */
function cepOf(fn: string, value: unknown): string {
  if (!withinCap(value)) {
    throw badInput(fn, "cep", "cep.R1", "cep is over 256 code points");
  }
  const key = trimmed(textOf(fn, "cep", "C-NORM-1", value)).replace(SEPARATORS, "");
  if (!EIGHT_DIGITS.test(key)) {
    const rule = SYMBOL.test(key) ? "cep.R2" : LETTER.test(key) ? "cep.R3" : "cep.R1";
    throw badInput(fn, "cep", rule, "cep is not 8 digits");
  }
  return key;
}

/** Eight digits from a provider reply, or `upstream` (cep.R25). */
function digitsOf(fn: string, value: string): string {
  if (!EIGHT_DIGITS.test(value)) {
    throw mismatch(fn);
  }
  return value;
}

/** A search term once trimmed, or `invalid_input` when it is shorter than three characters (cep.R13). */
function termOf(fn: string, field: string, value: unknown): string {
  if (!withinCap(value)) {
    throw badInput(fn, field, "cep.R13", `${field} is over 256 code points`);
  }
  if (typeof value !== "string" || !wellFormed(value)) {
    throw badInput(fn, field, "C-NORM-1", `${field} is not valid text`);
  }
  const term = trimmed(value);
  if ([...term].length < MIN_SEARCH) {
    throw badInput(fn, field, "cep.R13", `${field} has fewer than 3 characters`);
  }
  return term;
}

/** The provider and the client options of one call. `provider` is taken out here: the client refuses unknown options (C-OPT-1). */
function clientFor(fn: string, options: unknown): Client & { provider: "viaCep" | "brasilApi" } {
  const given: unknown = options ?? {};
  if (Object.prototype.toString.call(given) !== "[object Object]") {
    throw badArgument(fn, "options", "C-OPT-1", "options must be an object");
  }
  const { provider: chosen, ...rest } = given as GetAddressInfoOptions;
  const provider = chosen ?? "viaCep"; // null is not given (DEC-334)
  if (provider !== "viaCep" && provider !== "brasilApi") {
    throw badArgument(fn, "provider", "C-OPT-2", "provider is not viaCep or brasilApi");
  }
  return { ...clientOf(fn, provider === "viaCep" ? VIA_CEP : BRASIL_API, rest), provider };
}

/** cep.R25: the ViaCEP fields, with `cep` hyphen-free. */
function viaCepOf(fn: string, raw: Item): CepAddress {
  return {
    cep: digitsOf(fn, raw.text("cep").replace(DASH, "")),
    uf: raw.text("uf"),
    city: raw.text("localidade"),
    neighborhood: raw.text("bairro"),
    street: raw.text("logradouro"),
  };
}

/** cep.R25: the BrasilAPI fields. */
function brasilApiOf(fn: string, raw: Item): CepAddress {
  return {
    cep: digitsOf(fn, raw.text("cep")),
    uf: raw.text("state"),
    city: raw.text("city"),
    neighborhood: raw.text("neighborhood"),
    street: raw.text("street"),
  };
}

/** cep.R26: ViaCEP answers 200 with `erro` set when it does not have the CEP. */
function isNotFound(body: unknown): boolean {
  return (
    typeof body === "object" &&
    body !== null &&
    "erro" in body &&
    (body.erro === "true" || body.erro === true)
  );
}

/** The address of one CEP, or null when the provider does not have it (cep.R11, R26, R27). */
export async function getAddressInfo(
  value: string,
  options: GetAddressInfoOptions = {},
): Promise<CepAddress | null> {
  const fn = "cep.getAddressInfo";
  const client = clientFor(fn, options);
  const key = cepOf(fn, value);
  if (client.provider === "brasilApi") {
    return recordOr404(client, `/api/cep/v2/${key}`, (raw) => brasilApiOf(fn, raw));
  }
  const body = await getJson(client, `/ws/${key}/json/`);
  return isNotFound(body) ? null : viaCepOf(fn, new Item(fn, body));
}

/** Addresses of a UF, city and street search on ViaCEP, in the order of the reply, at most 50 (cep.R14, R28). */
export async function getInfoByAddress(
  uf: string,
  city: string,
  street: string,
  options?: ClientOptions,
): Promise<readonly CepAddress[]> {
  const fn = "cep.getInfoByAddress";
  const client = clientOf(fn, VIA_CEP, options);
  const state = ufOf(fn, uf);
  const town = termOf(fn, "city", city);
  const road = termOf(fn, "street", street);
  const body = await getJson(
    client,
    `/ws/${state}/${encodeURIComponent(town)}/${encodeURIComponent(road)}/json/`,
  );
  return listOf(fn, body, (raw) => viaCepOf(fn, raw));
}
