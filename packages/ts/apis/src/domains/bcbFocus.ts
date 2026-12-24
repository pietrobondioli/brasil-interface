import { badArgument, badInput, BrasilInterfaceApiError } from "../errors.js";
import { type ClientOptions, clientOf, get, jsonOf } from "../http.js";
import { parseDay } from "../isoDate.js";
import { Item, mismatch } from "../reply.js";
import { trimmed, withinCap, wellFormed } from "../text.js";

/** One annual expectation of the Focus survey (bcbFocus.R3). Decimals are texts; `null` fields are `null`. */
export interface Expectation {
  readonly indicator: string;
  readonly detail: string | null;
  /** ISO date of the survey, `YYYY-MM-DD`. */
  readonly surveyDate: string;
  /** The year the expectation is for, as the service writes it, e.g. `"2026"`. */
  readonly referenceYear: string;
  readonly mean: string;
  readonly median: string;
  readonly standardDeviation: string;
  readonly min: string | null;
  readonly max: string | null;
  readonly respondents: number | null;
  readonly baseCount: number;
}

const BASE_URL = "https://olinda.bcb.gov.br";
const PATH = "/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais";
const ORDER = "$orderby=Data%20desc,DataReferencia%20desc&$format=json";
const WHOLE = /^[0-9]+$/u;

/** A query value: every byte outside ASCII letters, digits and `-._~` as `%XX` (bcbFocus.R2). */
function encodeValue(text: string): string {
  return encodeURIComponent(text).replace(
    /[!'()*]/gu,
    (c) => `%${c.charCodeAt(0).toString(16).toUpperCase()}`,
  );
}

/** The indicator after C-NORM-2 and the length cap: a non-empty text, case kept (bcbFocus.R1). */
function indicatorOf(fn: string, value: unknown): string {
  if (!withinCap(value)) {
    throw badArgument(fn, "indicator", "bcbFocus.R1", "indicator is over 256 code points");
  }
  if (typeof value !== "string" || !wellFormed(value)) {
    throw badInput(fn, "indicator", "bcbFocus.R1", "indicator is not valid text");
  }
  const text = trimmed(value);
  if (text === "") {
    throw badArgument(fn, "indicator", "bcbFocus.R1", "indicator is empty");
  }
  return text;
}

/** A count (bcbFocus.R3): a whole number from 0 to 2^53 - 1, from its decimal text (118.0 is 118), else `upstream`. */
function wholeOf(fn: string, item: Item, name: string): number {
  const text = item.decimal(name);
  if (!WHOLE.test(text) || Number(text) > Number.MAX_SAFE_INTEGER) {
    throw mismatch(fn);
  }
  return Number(text);
}

/** A decimal field that the reply may send as null (bcbFocus.R3). */
function optionalDecimal(item: Item, record: Record<string, unknown>, name: string): string | null {
  return record[name] === null ? null : item.decimal(name);
}

/** A whole-number field that the reply may send as null (bcbFocus.R3). */
function optionalCount(
  fn: string,
  item: Item,
  record: Record<string, unknown>,
  name: string,
): number | null {
  return record[name] === null ? null : wholeOf(fn, item, name);
}

/** One row of the reply (bcbFocus.R3). A missing key is `upstream`; `null` is none for the optional fields. */
function expectationOf(fn: string, row: unknown): Expectation {
  const item = new Item(fn, row);
  const record = row as Record<string, unknown>;
  if (parseDay(item.text("Data")) === undefined) {
    throw mismatch(fn);
  }
  return {
    indicator: item.text("Indicador"),
    detail: item.optText("IndicadorDetalhe"),
    surveyDate: item.text("Data"),
    referenceYear: item.text("DataReferencia"),
    mean: item.decimal("Media"),
    median: item.decimal("Mediana"),
    standardDeviation: item.decimal("DesvioPadrao"),
    min: optionalDecimal(item, record, "Minimo"),
    max: optionalDecimal(item, record, "Maximo"),
    respondents: optionalCount(fn, item, record, "numeroRespondentes"),
    baseCount: wholeOf(fn, item, "baseCalculo"),
  };
}

/**
 * The annual expectations of one Focus indicator (Banco Central do Brasil), newest survey first, in the order the
 * service gives. An unknown indicator gives an empty list. Throws {@link BrasilInterfaceApiError}:
 * `invalid_argument` for an empty indicator, one over 256 code points (C-NORM-8) or a bad option, `invalid_input`
 * for a value that is not text or not valid text, and a network or upstream kind when the call fails.
 */
export async function getExpectations(
  indicator: string,
  options?: ClientOptions,
): Promise<readonly Expectation[]> {
  const fn = "bcbFocus.getExpectations";
  const client = clientOf(fn, BASE_URL, options);
  const text = indicatorOf(fn, indicator);
  const quoted = encodeValue(text.replaceAll("'", "''"));
  const reply = await get(client, `${PATH}?$filter=Indicador%20eq%20%27${quoted}%27&${ORDER}`);
  if (reply.status === 404) {
    throw new BrasilInterfaceApiError("not_found", fn, `${fn}: HTTP 404`, { rule: "bcbFocus.R6" });
  }
  const { value } = new Object(jsonOf(reply.text, true)) as { value?: unknown };
  if (!Array.isArray(value)) {
    throw mismatch(fn);
  }
  return value.map((row) => expectationOf(fn, row));
}
