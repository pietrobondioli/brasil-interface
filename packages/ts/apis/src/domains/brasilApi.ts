import { type ClientOptions, clientOf, getJson, recordOr404 } from "../http.js";
import { badArgument, badInput } from "../errors.js";
import { Item, by, listOf, mismatch } from "../reply.js";
import { trimmed, wellFormed, withinCap } from "../text.js";

/** A bank or payment institution, as BrasilAPI lists it. */
export interface Bank {
  /** The ISPB, eight digits. */
  readonly ispb: string;
  readonly name: string;
  /** The COMPE code, or null for an institution that has none. */
  readonly code: number | null;
  readonly fullName: string;
}

/** The state and the cities of an area code (DDD). */
export interface DddInfo {
  /** The UF, e.g. `"SP"`. */
  readonly state: string;
  /** The city names, in the order of the reply. */
  readonly cities: readonly string[];
}

/** A national holiday. */
export interface Holiday {
  /** ISO date, `YYYY-MM-DD`. */
  readonly date: string;
  readonly name: string;
  /** For example `"national"`. */
  readonly category: string;
}

/** A car brand of the FIPE table. */
export interface FipeBrand {
  /** The FIPE brand code, as text. */
  readonly code: string;
  readonly name: string;
}

/** A company in the CNPJ register. */
export interface CnpjInfo {
  readonly cnpj: string;
  readonly legalName: string;
  /** Empty text when the company has no trade name. */
  readonly tradeName: string;
  /** The registration status, e.g. `"ATIVA"`. */
  readonly status: string;
  /** ISO date, or null. */
  readonly openedOn: string | null;
  readonly city: string;
  readonly uf: string;
  /** The CEP, eight digits. */
  readonly zipCode: string;
}

/** A book, by its ISBN-13. */
export interface IsbnBook {
  readonly isbn: string;
  readonly title: string;
  readonly subtitle: string | null;
  readonly authors: readonly string[];
  readonly publisher: string | null;
  readonly year: number | null;
}

/** An NCM code (Mercosur Common Nomenclature), with its validity. */
export interface NcmCode {
  /** Eight digits, without the dots. */
  readonly code: string;
  /** As the service sends it, HTML markup included. */
  readonly description: string;
  /** ISO date. */
  readonly startDate: string;
  /** ISO date; `9999-12-31` when the code has no end. */
  readonly endDate: string;
}

/** An institution that takes part in Pix. */
export interface PixParticipant {
  readonly ispb: string;
  readonly name: string;
  readonly shortName: string;
  readonly modality: string;
  readonly participationType: string;
  /** ISO date, or null. */
  readonly startedOn: string | null;
}

/** Whether a `.br` domain is free to register. */
export interface DomainAvailability {
  /** The domain, lower case. */
  readonly domain: string;
  readonly available: boolean;
}

/** A reference rate or index. */
export interface Rate {
  readonly name: string;
  /** The rate as a decimal string, e.g. `"13.75"`. */
  readonly value: string;
}

/** One day of a CPTEC forecast. */
export interface CptecDay {
  /** ISO date. */
  readonly date: string;
  readonly condition: string;
  readonly min: number | null;
  readonly max: number | null;
}

/** The forecast of a city of CPTEC. */
export interface CptecForecast {
  readonly city: string;
  readonly state: string;
  /** ISO date of the forecast. */
  readonly updatedOn: string;
  /** The days, in the order of the reply. */
  readonly days: readonly CptecDay[];
}

const BASE_URL = "https://brasilapi.com.br";
const SEPARATORS_CNPJ = /[./ -]/gu;
const SEPARATORS_ISBN = /[ -]/gu;
const DIGITS_14 = /^[0-9]{14}$/u;
const DIGITS_2 = /^[0-9]{2}$/u;
const DIGITS_8 = /^[0-9]{8}$/u;
const ISBN = /^(?:[0-9]{9}[0-9X]|[0-9]{13})$/iu;
const DOT = /\./gu;
const DOMAIN = /^(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+br$/u;
const UPPER = /[A-Z]+/gu;
const DOMAIN_LONGEST = 253;
const YEAR_FIRST = 1900;
const YEAR_LAST = 2199;
const SAFE_MAX = Number.MAX_SAFE_INTEGER;

/** The argument that a rule checks: the function, the field and the rule id. */
interface Arg {
  readonly fn: string;
  readonly field: string;
  readonly rule: string;
}

/** The key once trimmed and its separators removed: its form must match, else `invalid_argument` (brasilApi.R3, R6, R11, R13). */
function keyOf(arg: Arg, value: unknown, form: RegExp, strip?: RegExp): string {
  if (!withinCap(value)) {
    throw badArgument(arg.fn, arg.field, arg.rule, `${arg.field} is over 256 code points`);
  }
  if (typeof value === "string" && !wellFormed(value)) {
    throw badInput(arg.fn, arg.field, "C-NORM-1", `${arg.field} is not valid text`);
  }
  const plain = trimmed(value);
  const key = strip === undefined ? plain : plain.replace(strip, "");
  if (!form.test(key)) {
    throw badArgument(arg.fn, arg.field, arg.rule, `${arg.field} has the wrong form`);
  }
  return key;
}

/** A whole number inside the range, else `invalid_argument` (brasilApi.R8, R19). */
function intIn(arg: Arg, value: unknown, low: number, high: number): number {
  if (!Number.isSafeInteger(value) || (value as number) < low || (value as number) > high) {
    throw badArgument(arg.fn, arg.field, arg.rule, `${arg.field} is outside ${low} to ${high}`);
  }
  return value as number;
}

/** The domain once trimmed and lower-cased in ASCII (brasilApi.R16). */
function domainOf(fn: string, value: unknown): string {
  if (!withinCap(value)) {
    throw badArgument(fn, "domain", "brasilApi.R16", "domain is over 256 code points");
  }
  if (typeof value === "string" && !wellFormed(value)) {
    throw badInput(fn, "domain", "C-NORM-1", "domain is not valid text");
  }
  const key = trimmed(value).replace(UPPER, (s) => s.toLowerCase());
  if (key.length > DOMAIN_LONGEST || !DOMAIN.test(key)) {
    throw badArgument(fn, "domain", "brasilApi.R16", "domain is not a .br name");
  }
  return key;
}

/** brasilApi.R4: a CnpjInfo. */
function cnpjOf(raw: Item): CnpjInfo {
  return {
    cnpj: raw.text("cnpj"),
    legalName: raw.text("razao_social"),
    tradeName: raw.text("nome_fantasia"),
    status: raw.text("descricao_situacao_cadastral"),
    openedOn: raw.optText("data_inicio_atividade"),
    city: raw.text("municipio"),
    uf: raw.text("uf"),
    zipCode: raw.digits("cep", 8),
  };
}

/** brasilApi.R5: a Bank. */
function bankOf(raw: Item): Bank {
  return {
    ispb: raw.text("ispb"),
    name: raw.text("name"),
    code: raw.optInt("code"),
    fullName: raw.text("fullName"),
  };
}

/** brasilApi.R9: a Holiday. */
function holidayOf(raw: Item): Holiday {
  return { date: raw.text("date"), name: raw.text("name"), category: raw.text("type") };
}

/** brasilApi.R10: a FipeBrand. */
function brandOf(raw: Item): FipeBrand {
  return { code: raw.text("valor"), name: raw.text("nome") };
}

/** brasilApi.R12: an IsbnBook. */
function isbnOf(raw: Item): IsbnBook {
  return {
    isbn: raw.digits("isbn", 13),
    title: raw.text("title"),
    subtitle: raw.optText("subtitle"),
    authors: raw.texts("authors"),
    publisher: raw.optText("publisher"),
    year: raw.optInt("year"),
  };
}

/** brasilApi.R14: an NcmCode. */
function ncmOf(raw: Item): NcmCode {
  return {
    code: raw.digits("codigo", 8, DOT),
    description: raw.text("descricao"),
    startDate: raw.text("data_inicio"),
    endDate: raw.text("data_fim"),
  };
}

/** brasilApi.R15: a PixParticipant. */
function participantOf(raw: Item): PixParticipant {
  return {
    ispb: raw.text("ispb"),
    name: raw.text("nome"),
    shortName: raw.text("nome_reduzido"),
    modality: raw.text("modalidade_participacao"),
    participationType: raw.text("tipo_participacao"),
    startedOn: raw.optText("inicio_operacao"),
  };
}

/** brasilApi.R18: a Rate. */
function rateOf(raw: Item): Rate {
  return { name: raw.text("nome"), value: raw.decimal("valor") };
}

/** brasilApi.R19, R20: a CptecDay. */
function dayOf(raw: Item): CptecDay {
  return {
    date: raw.text("data"),
    condition: raw.text("condicao_desc"),
    min: raw.optInt("min"),
    max: raw.optInt("max"),
  };
}

/** brasilApi.R20: a CptecForecast. */
function forecastOf(raw: Item): CptecForecast {
  return {
    city: raw.text("cidade"),
    state: raw.text("estado"),
    updatedOn: raw.text("atualizado_em"),
    days: listOf("brasilApi.cptec", raw.array("clima"), dayOf),
  };
}

/** brasilApi.R7: a DddInfo. */
function dddOf(raw: Item): DddInfo {
  return { state: raw.text("state"), cities: raw.texts("cities") };
}

/** brasilApi.R17: a DomainAvailability. Only the three statuses the service gives are read (R17). */
function availabilityOf(fn: string, raw: Item): DomainAvailability {
  const status = raw.text("status");
  if (status !== "AVAILABLE" && status !== "REGISTERED" && status !== "UNAVAILABLE") {
    throw mismatch(fn);
  }
  return { domain: raw.text("fqdn"), available: status === "AVAILABLE" };
}

/** The CNPJ of one company, with the 14 digits the route takes (brasilApi.R3). */
export async function cnpj(value: string, options?: ClientOptions): Promise<CnpjInfo> {
  const fn = "brasilApi.cnpj";
  const client = clientOf(fn, BASE_URL, options);
  const key = keyOf({ fn, field: "cnpj", rule: "brasilApi.R3" }, value, DIGITS_14, SEPARATORS_CNPJ);
  const body = await getJson(client, `/api/cnpj/v1/${key}`, {
    field: "cnpj",
    rule: "brasilApi.R3",
  });
  return cnpjOf(new Item(fn, body));
}

/** Every bank and payment institution, by ISPB (brasilApi.R5). */
export async function banks(options?: ClientOptions): Promise<readonly Bank[]> {
  const fn = "brasilApi.banks";
  const body = await getJson(clientOf(fn, BASE_URL, options), "/api/banks/v1");
  return listOf(fn, body, bankOf).sort(by((b) => b.ispb));
}

/** The state and the cities of an area code, or null when there is no such DDD (brasilApi.R6, R7). */
export async function ddd(value: string, options?: ClientOptions): Promise<DddInfo | null> {
  const fn = "brasilApi.ddd";
  const client = clientOf(fn, BASE_URL, options);
  const key = keyOf({ fn, field: "ddd", rule: "brasilApi.R6" }, value, DIGITS_2);
  return await recordOr404(client, `/api/ddd/v1/${key}`, dddOf, {
    field: "ddd",
    rule: "brasilApi.R6",
  });
}

/** The national holidays of one year, from 1900 to 2199 (brasilApi.R8, R9). */
export async function holidays(year: number, options?: ClientOptions): Promise<readonly Holiday[]> {
  const fn = "brasilApi.holidays";
  const client = clientOf(fn, BASE_URL, options);
  const checked = intIn({ fn, field: "year", rule: "brasilApi.R8" }, year, YEAR_FIRST, YEAR_LAST);
  const body = await getJson(client, `/api/feriados/v1/${checked}`);
  return listOf(fn, body, holidayOf).sort(by((h) => `${h.date} ${h.name}`));
}

/** The car brands of the FIPE table (brasilApi.R10). The price lookup is not specified. */
export async function fipe(options?: ClientOptions): Promise<readonly FipeBrand[]> {
  const fn = "brasilApi.fipe";
  const body = await getJson(clientOf(fn, BASE_URL, options), "/api/fipe/marcas/v1");
  return listOf(fn, body, brandOf).sort(by((b) => b.code));
}

/** One book by its ISBN, with the hyphens and spaces removed (brasilApi.R11, R12). */
export async function isbn(value: string, options?: ClientOptions): Promise<IsbnBook> {
  const fn = "brasilApi.isbn";
  const client = clientOf(fn, BASE_URL, options);
  const key = keyOf(
    { fn, field: "isbn", rule: "brasilApi.R11" },
    value,
    ISBN,
    SEPARATORS_ISBN,
  ).toUpperCase();
  const body = await getJson(client, `/api/isbn/v1/${key}`, {
    field: "isbn",
    rule: "brasilApi.R11",
  });
  return isbnOf(new Item(fn, body));
}

/** One NCM code, or null when the code is not in the nomenclature (brasilApi.R13, R14). */
export async function ncm(value: string, options?: ClientOptions): Promise<NcmCode | null> {
  const fn = "brasilApi.ncm";
  const client = clientOf(fn, BASE_URL, options);
  const key = keyOf({ fn, field: "code", rule: "brasilApi.R13" }, value, DIGITS_8, DOT);
  return await recordOr404(client, `/api/ncm/v1/${key}`, ncmOf);
}

/** The institutions that take part in Pix, by ISPB (brasilApi.R15). */
export async function pixParticipants(options?: ClientOptions): Promise<readonly PixParticipant[]> {
  const fn = "brasilApi.pixParticipants";
  const body = await getJson(clientOf(fn, BASE_URL, options), "/api/pix/v1/participants");
  return listOf(fn, body, participantOf).sort(by((p) => p.ispb));
}

/** Whether a `.br` domain is free to register (brasilApi.R16, R17). Not RDAP (DEC-66). */
export async function registroBrAvailability(
  domain: string,
  options?: ClientOptions,
): Promise<DomainAvailability> {
  const fn = "brasilApi.registroBrAvailability";
  const client = clientOf(fn, BASE_URL, options);
  const key = domainOf(fn, domain);
  const body = await getJson(client, `/api/registrobr/v1/${key}`);
  return availabilityOf(fn, new Item(fn, body));
}

/** The reference rates and indexes, by name (brasilApi.R18). */
export async function rates(options?: ClientOptions): Promise<readonly Rate[]> {
  const fn = "brasilApi.rates";
  const body = await getJson(clientOf(fn, BASE_URL, options), "/api/taxas/v1", undefined, true);
  return listOf(fn, body, rateOf).sort(by((r) => r.name));
}

/** The forecast of a CPTEC city by its city code, or null when there is no such city (brasilApi.R19, R20). */
export async function cptec(
  cityId: number,
  options?: ClientOptions,
): Promise<CptecForecast | null> {
  const fn = "brasilApi.cptec";
  const client = clientOf(fn, BASE_URL, options);
  const id = intIn({ fn, field: "cityId", rule: "brasilApi.R19" }, cityId, 1, SAFE_MAX);
  return await recordOr404(client, `/api/cptec/v1/clima/previsao/${id}`, forecastOf);
}
