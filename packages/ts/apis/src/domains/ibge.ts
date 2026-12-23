import { type ClientOptions, clientOf, getJson } from "../http.js";
import { Item, by, listOf } from "../reply.js";
import { codeOf, ufOf } from "../text.js";

/** One of the five macro-regions of Brazil, as IBGE publishes it. */
export interface Region {
  /** The IBGE region code. */
  readonly ibgeCode: string;
  /** The short code, e.g. `"SE"`. */
  readonly code: string;
  /** The region name. */
  readonly name: string;
}

/** One of the 27 federative units, with its region. */
export interface State {
  /** The IBGE state code. */
  readonly ibgeCode: string;
  /** The UF, e.g. `"SP"`. */
  readonly uf: string;
  /** The state name. */
  readonly name: string;
  /** The macro-region the state belongs to. */
  readonly region: Region;
}

/** A municipality, as IBGE publishes it. */
export interface Municipality {
  /** The 7-digit IBGE code. */
  readonly ibgeCode: string;
  /** The municipality name. */
  readonly name: string;
  /** The UF, e.g. `"SP"`. */
  readonly uf: string;
}

/** A CNAE subclass (economic activity classification), as IBGE publishes it. */
export interface CnaeSubclass {
  readonly code: string;
  readonly description: string;
  readonly classCode: string;
  readonly observations: readonly string[];
}

const BASE_URL = "https://servicodados.ibge.gov.br";

function regionOf(raw: Item): Region {
  return { ibgeCode: raw.id(), code: raw.text("sigla"), name: raw.text("nome") };
}

function stateOf(raw: Item): State {
  return {
    ibgeCode: raw.id(),
    uf: raw.text("sigla"),
    name: raw.text("nome"),
    region: regionOf(raw.item("regiao")),
  };
}

/** The UF is read under `regiao-imediata`: `microrregiao` is null for some municipalities (R8). */
function municipalityOf(raw: Item): Municipality {
  const uf = raw.item("regiao-imediata").item("regiao-intermediaria").item("UF");
  return { ibgeCode: raw.id(), name: raw.text("nome"), uf: uf.text("sigla") };
}

function cnaeOf(raw: Item): CnaeSubclass {
  return {
    code: raw.id(),
    description: raw.text("descricao"),
    classCode: raw.item("classe").id(),
    observations: raw.texts("observacoes"),
  };
}

/** A record, or null for the empty list the API gives for an unknown code (R11). */
function oneOf<T>(fn: string, body: unknown, read: (raw: Item) => T): T | null {
  return Array.isArray(body) && body.length === 0 ? null : read(new Item(fn, body));
}

/** The 27 states and their regions, by UF. */
export async function listStates(options?: ClientOptions): Promise<readonly State[]> {
  const fn = "ibge.listStates";
  const body = await getJson(clientOf(fn, BASE_URL, options), "/api/v1/localidades/estados");
  return listOf(fn, body, stateOf).sort(by((s) => s.uf));
}

/** The five regions, by code. */
export async function listRegions(options?: ClientOptions): Promise<readonly Region[]> {
  const fn = "ibge.listRegions";
  const body = await getJson(clientOf(fn, BASE_URL, options), "/api/v1/localidades/regioes");
  return listOf(fn, body, regionOf).sort(by((r) => r.code));
}

/** The municipalities of a UF, by IBGE code. */
export async function listMunicipalities(
  uf: string,
  options?: ClientOptions,
): Promise<readonly Municipality[]> {
  const fn = "ibge.listMunicipalities";
  const client = clientOf(fn, BASE_URL, options);
  const body = await getJson(client, `/api/v1/localidades/estados/${ufOf(fn, uf)}/municipios`);
  return listOf(fn, body, municipalityOf).sort(by((m) => m.ibgeCode));
}

/** A municipality by its 7-digit IBGE code, or null when IBGE has none with that code. */
export async function getMunicipality(
  code: string,
  options?: ClientOptions,
): Promise<Municipality | null> {
  const fn = "ibge.getMunicipality";
  const client = clientOf(fn, BASE_URL, options);
  const body = await getJson(client, `/api/v1/localidades/municipios/${codeOf(fn, code)}`);
  return oneOf(fn, body, municipalityOf);
}

/** A CNAE subclass by its 7-digit code, or null when IBGE has none with that code. */
export async function getCnae(code: string, options?: ClientOptions): Promise<CnaeSubclass | null> {
  const fn = "ibge.getCnae";
  const client = clientOf(fn, BASE_URL, options);
  const body = await getJson(client, `/api/v2/cnae/subclasses/${codeOf(fn, code)}`);
  return oneOf(fn, body, cnaeOf);
}
