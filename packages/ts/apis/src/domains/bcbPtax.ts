import { badArgument, badInput, BrasilInterfaceApiError } from "../errors.js";
import { type ClientOptions, clientOf, get, jsonOf } from "../http.js";
import { isoDate, parseDay } from "../isoDate.js";
import { Item, mismatch } from "../reply.js";
import { trimmed, withinCap, wellFormed } from "../text.js";

/** The closing PTAX rate of one currency on one day. `buy` and `sell` are decimal texts (bcbPtax.R4). */
export interface PtaxRate {
  /** ISO date, `YYYY-MM-DD`: the date asked for. */
  readonly date: string;
  /** The currency code, three upper-case letters. */
  readonly currency: string;
  /** The buying rate, e.g. `"4.9931"`. */
  readonly buy: string;
  /** The selling rate, e.g. `"4.9937"`. */
  readonly sell: string;
}

const BASE_URL = "https://olinda.bcb.gov.br";
const CLOSING = "Fechamento PTAX";
const CURRENCY = /^[A-Z]{3}$/u;

/** The currency code after C-NORM-2 and C-NORM-5: three ASCII letters, upper case (bcbPtax.R1). */
function currencyOf(fn: string, value: unknown): string {
  if (typeof value !== "string") {
    throw badInput(fn, "currency", "bcbPtax.R1", "currency must be a string");
  }
  if (!withinCap(value) || !wellFormed(value)) {
    throw badInput(fn, "currency", "bcbPtax.R1", "currency is not valid text");
  }
  const code = trimmed(value).replace(/[a-z]/gu, (c) => c.toUpperCase());
  if (!CURRENCY.test(code)) {
    throw badArgument(fn, "currency", "bcbPtax.R1", "currency must be three letters");
  }
  return code;
}

/** The closing bulletin of a reply (bcbPtax.R4): the latest `Fechamento PTAX`, or none (R5). */
function closingOf(fn: string, body: unknown): Item | undefined {
  const { value } = new Object(body) as { value?: unknown };
  if (!Array.isArray(value)) {
    throw mismatch(fn);
  }
  let best: Item | undefined;
  let bestTime = "";
  for (const row of value) {
    const item = new Item(fn, row);
    const bulletin = item.text("tipoBoletim");
    const time = item.text("dataHoraCotacao");
    if (bulletin === CLOSING && (best === undefined || time > bestTime)) {
      best = item;
      bestTime = time;
    }
  }
  return best;
}

/**
 * The PTAX closing rate of a currency on a date (Banco Central do Brasil), or `null` when there is none:
 * a weekend, a holiday, a future date, or a code the BCB does not publish. Throws {@link BrasilInterfaceApiError}:
 * `invalid_argument` for a bad currency or option, `invalid_input` for a bad date, and a network or upstream kind when the call fails.
 */
export async function getRate(
  currency: string,
  date: string,
  options?: ClientOptions,
): Promise<PtaxRate | null> {
  const fn = "bcbPtax.getRate";
  const client = clientOf(fn, BASE_URL, options);
  const code = currencyOf(fn, currency);
  const day = parseDay(date);
  if (day === undefined) {
    throw badInput(fn, "date", "bcbPtax.R2", "date is not an ISO date");
  }
  const [year, month, dayOfMonth] = isoDate(day).split("-");
  const path =
    "/olinda/servico/PTAX/versao/v1/odata/CotacaoMoedaDia(moeda=@moeda,dataCotacao=@dataCotacao)" +
    `?@moeda='${code}'&@dataCotacao='${month}-${dayOfMonth}-${year}'&$format=json`;
  const reply = await get(client, path);
  if (reply.status === 404) {
    throw new BrasilInterfaceApiError("not_found", fn, `${fn}: HTTP 404`, { rule: "bcbPtax.R6" });
  }
  const row = closingOf(fn, jsonOf(reply.text, true));
  if (row === undefined) {
    return null;
  }
  return {
    date: isoDate(day),
    currency: code,
    buy: row.decimal("cotacaoCompra"),
    sell: row.decimal("cotacaoVenda"),
  };
}
