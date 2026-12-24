import { BrasilInterfaceError, badArgument } from "../errors.js";
import { trim } from "../normalise.js";
import { isAbsent, isRecord } from "../options.js";

/** The fields {@link build} puts into a static Pix BR Code. */
export interface PixCodeInput {
  /** The Pix key. */
  readonly pixKey: string;
  /** The merchant name. */
  readonly merchantName: string;
  /** The merchant city. */
  readonly merchantCity: string;
  /** Optional amount. Leave the field out to omit it. */
  readonly amount?: string | null;
  /** Optional transaction ID. Leave the field out to omit it. */
  readonly txid?: string | null;
  /** Optional description. Leave the field out to omit it. */
  readonly description?: string | null;
}

/** What {@link getInfo} returns for a valid Pix BR Code. */
export interface PixCodeInfo {
  readonly pixKey: string | null;
  readonly url: string | null;
  readonly description: string | null;
  readonly amount: string | null;
  readonly txid: string;
  readonly merchantName: string;
  readonly merchantCity: string;
}

const MAX_CHARS = 512; // R1, instead of the 256 of C-NORM-8
const GUI = "br.gov.bcb.pix";
const NO_TXID = "***";
const MAX_TEMPLATE = 99; // R16: a length has two digits
const MAX_ADDITIONAL = 29; // R18
const CRC_LENGTH = 4;
const AMOUNT_MAX = 13;

const PRINTABLE = /^[ -~]*$/u; // R2
const FIELD = /^[0-9]{4}$/u;
const CRC = /^[0-9A-Fa-f]{4}$/u;
const AMOUNT = /^(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?$/u; // R21, R22
const AMOUNT_CHARS = /^[+-]?[0-9]+(?:\.[0-9]+)?$/u; // R22: written like an amount, but not in the form

type Fields = readonly (readonly [string, string])[];
type Rules = readonly (readonly [string, RegExp, string])[];

/** What each root field must match when it is there, in order, and the rule it breaks (R23 to R27). */
const ROOT: Rules = [
  ["52", /^[0-9]{4}$/u, "pixCode.R23"],
  ["53", /^986$/u, "pixCode.R23"],
  ["58", /^BR$/u, "pixCode.R23"],
  ["59", /^.{1,25}$/u, "pixCode.R24"],
  ["60", /^.{1,15}$/u, "pixCode.R25"],
  ["61", /^.+$/u, "pixCode.R26"],
  ["01", /^.{2}$/u, "pixCode.R27"],
];
const REQUIRED = ["00", "52", "53", "58", "59", "60", "62", "63"]; // R7
/** What each field of the Pix template must match (R14, R15, R17). */
const PIX: Rules = [
  ["01", /^.{1,77}$/u, "pixCode.R14"],
  ["02", /^.{1,72}$/u, "pixCode.R15"],
  ["25", /^(?![A-Za-z][A-Za-z0-9+.-]*:\/\/).{1,77}$/u, "pixCode.R17"],
];
/** What each text field of `build` must match, and the rule it breaks (R20, R24, R25, R33). */
const INPUT: Readonly<Record<string, readonly [RegExp, string]>> = {
  pixKey: [/^[!-~]{1,77}$/u, "pixCode.R33"],
  merchantName: [/^[ -~]{1,25}$/u, "pixCode.R24"],
  merchantCity: [/^[ -~]{1,15}$/u, "pixCode.R25"],
  txid: [/^(?:\*{3}|[A-Za-z0-9]{1,25})$/u, "pixCode.R20"],
  description: [/^[ -~]{1,72}$/u, "pixCode.R15"],
};
const FIELDS: readonly (keyof PixCodeInput)[] = [
  "pixKey",
  "merchantName",
  "merchantCity",
  "amount",
  "txid",
  "description",
];
const PRINTED = ["merchantName", "merchantCity", "description"]; // R2 comes before the length rule
const OPTIONAL = ["amount", "txid", "description"];

/** CRC-16/CCITT-FALSE of ASCII text, as four upper-case hex digits (R9). */
function crc16(text: string): string {
  let crc = 0xff_ff;
  for (const c of text) {
    crc ^= c.charCodeAt(0) << 8;
    for (let bit = 0; bit < 8; bit += 1) {
      crc = (crc << 1) ^ (crc >= 0x80_00 ? 0x1_10_21 : 0);
    }
  }
  return crc.toString(16).toUpperCase().padStart(CRC_LENGTH, "0");
}

/** One field: ID, two-digit length, value (R3). */
function tlv(id: string, value: string): string {
  return `${id}${String(value.length).padStart(2, "0")}${value}`;
}

/** The fields of a payload or template in order, repeated IDs kept; undefined on a bad layout (R3). */
function fieldsOf(text: string): Fields | undefined {
  const fields: [string, string][] = [];
  let at = 0;
  while (at < text.length) {
    const head = text.slice(at, at + 4);
    const end = at + 4 + Number(head.slice(2));
    if (!FIELD.test(head) || end > text.length) {
      return undefined;
    }
    fields.push([head.slice(0, 2), text.slice(at + 4, end)]);
    at = end;
  }
  return fields;
}

/** The rule of the first field that is there and does not match, or undefined (R14 to R27). */
function firstMismatch(fields: ReadonlyMap<string, string>, rules: Rules): string | undefined {
  for (const [id, rule, ruleId] of rules) {
    const value = fields.get(id);
    if (value !== undefined && !rule.test(value)) {
      return ruleId;
    }
  }
  return undefined;
}

/** The rule an amount breaks: R21 for the form, R22 for a number written wrong (R21, R22). */
function amountRule(amount: string): string | undefined {
  if (AMOUNT.test(amount)) {
    return undefined;
  }
  return amount.length <= AMOUNT_MAX && AMOUNT_CHARS.test(amount) ? "pixCode.R22" : "pixCode.R21";
}

/** The rule the root fields break (R5 to R10), or undefined. */
function rootRule(
  fields: Fields,
  root: ReadonlyMap<string, string>,
  sub: ReadonlyMap<string, string>,
): string | undefined {
  if (root.size !== fields.length) {
    return "pixCode.R5";
  }
  if ((root.get("00") ?? "01") !== "01") {
    return "pixCode.R6";
  }
  if (REQUIRED.some((id) => !root.has(id)) || !sub.has("05")) {
    return "pixCode.R7";
  }
  if (fields[fields.length - 1]?.[0] !== "63") {
    return "pixCode.R8";
  }
  const crc = root.get("63") as string; // required, see above
  if (!CRC.test(crc)) {
    return "pixCode.R9";
  }
  return crc === crc.toUpperCase() ? undefined : "pixCode.R10";
}

/** The one Pix template of the root (R11 to R13), or the rule the templates break. */
function pixOf(
  templates: readonly ReadonlyMap<string, string>[],
): ReadonlyMap<string, string> | string {
  const pix = templates.filter((t) => (t.get("00") ?? "").toLowerCase() === GUI);
  if (pix.length === 0 || templates.some((t) => !t.has("00"))) {
    return "pixCode.R11";
  }
  if (pix.length > 1) {
    return "pixCode.R12";
  }
  const [only] = pix as [ReadonlyMap<string, string>];
  return only.has("01") || only.has("25") ? only : "pixCode.R13";
}

/** The rule the values of the root fields break (R18, R21 to R27), or undefined. */
function rootValuesRule(root: ReadonlyMap<string, string>, txid: string): string | undefined {
  if (txid === "" || (root.get("62") as string).length > MAX_ADDITIONAL) {
    return "pixCode.R18";
  }
  const amount = root.get("54");
  return (amount === undefined ? undefined : amountRule(amount)) ?? firstMismatch(root, ROOT);
}

/** What a payload says, or the first rule of its shape that it breaks (R1 to R27, R35). */
function read(value: unknown): PixCodeInfo | string {
  if (typeof value !== "string") {
    return "pixCode.R1";
  }
  const text = trim(value);
  if ([...text].length > MAX_CHARS) {
    return "pixCode.R1";
  }
  if (!PRINTABLE.test(text)) {
    return "pixCode.R2";
  }
  const fields = fieldsOf(text);
  if (fields === undefined) {
    return "pixCode.R3";
  }
  const templates: [string, Fields][] = [];
  for (const [id, body] of fields) {
    if ((id >= "26" && id <= "51") || id === "62") {
      const inner = fieldsOf(body);
      if (inner === undefined) {
        return "pixCode.R4";
      }
      templates.push([id, inner]);
    }
  }
  const root = new Map(fields);
  const sub = new Map(templates.find(([id]) => id === "62")?.[1]);
  const rule = rootRule(fields, root, sub);
  if (rule !== undefined) {
    return rule;
  }
  const only = pixOf(templates.filter(([id]) => id !== "62").map(([, t]) => new Map(t)));
  if (typeof only === "string") {
    return only;
  }
  // rootRule has made sure fields 05, 59 and 60 are there.
  const txid = sub.get("05") as string;
  const more = firstMismatch(only, PIX) ?? rootValuesRule(root, txid);
  if (more !== undefined) {
    return more;
  }
  if (templates.some(([, t]) => new Map(t).size !== t.length)) {
    return "pixCode.R35";
  }
  return {
    pixKey: only.get("01") ?? null,
    url: only.get("25") ?? null,
    description: only.get("02") ?? null,
    amount: root.get("54") ?? null,
    txid,
    merchantName: root.get("59") as string,
    merchantCity: root.get("60") as string,
  };
}

/** Whether the last four characters are the CRC of the rest (R9). */
function crcOk(value: string): boolean {
  const text = trim(value);
  return crc16(text.slice(0, -CRC_LENGTH)) === text.slice(-CRC_LENGTH);
}

/** `field` of `build` is wrong: R34 for a value of the wrong type, or the rule the field breaks. */
function badField(field: string, rule = "pixCode.R34"): BrasilInterfaceError {
  return badArgument("pixCode.build", field, rule, `bad ${field}`);
}

/**
 * Says whether the payload is a valid Pix BR Code: layout, mandatory fields, Pix GUI and CRC.
 * Never throws because of the value.
 */
export function isValid(value: string): boolean {
  return typeof read(value) !== "string" && crcOk(value);
}

/**
 * Reads a valid Pix BR Code and returns its key or URL, amount, txid, name and city. Throws for an invalid value.
 */
export function getInfo(value: string): PixCodeInfo {
  const fn = "pixCode.getInfo";
  const reading = read(value);
  if (typeof reading === "string") {
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value is not a Pix code`, {
      rule: reading,
    });
  }
  if (!crcOk(value)) {
    throw new BrasilInterfaceError("invalid_check_digit", fn, `${fn}: the CRC does not match`, {
      rule: "pixCode.R9",
    });
  }
  return reading;
}

/** The rule a field of `build` breaks, or undefined. A value that is not text breaks R34. */
function fieldRule(name: string, value: unknown): string | undefined {
  if (typeof value !== "string") {
    return "pixCode.R34";
  }
  if (name === "amount") {
    return amountRule(value);
  }
  if (PRINTED.includes(name) && !PRINTABLE.test(value)) {
    return "pixCode.R2";
  }
  const check = INPUT[name];
  return check?.[0].test(value) ? undefined : check?.[1];
}

/**
 * An undeclared key first (C-OPT-1). Then each field keeps its rule, in the order key, name, city, amount, txid,
 * description (R34).
 */
function checkFields(fields: unknown): void {
  if (!isRecord(fields)) {
    throw badField("fields");
  }
  const unknown = Object.keys(fields).find((key) => !FIELDS.some((name) => name === key));
  if (unknown !== undefined) {
    throw badArgument("pixCode.build", unknown, "C-OPT-1", `unknown field ${unknown}`);
  }
  const given = fields as Partial<Record<keyof PixCodeInput, unknown>>;
  for (const name of FIELDS) {
    const value = given[name];
    if (isAbsent(value) && OPTIONAL.includes(name)) {
      continue;
    }
    const rule = fieldRule(name, value);
    if (rule !== undefined) {
      throw badField(name, rule);
    }
  }
}

/**
 * Builds a static Pix BR Code from the key, the name and the city, and from the amount, txid and description when given.
 * Throws {@link BrasilInterfaceError} (`invalid_argument`) for a field that is wrong or that the record does not have.
 */
export function build(fields: PixCodeInput): string {
  checkFields(fields);
  const amount = fields.amount ?? null;
  const description = fields.description ?? null;
  const pix =
    tlv("00", GUI) +
    tlv("01", fields.pixKey) +
    (description === null ? "" : tlv("02", description));
  if (pix.length > MAX_TEMPLATE) {
    throw badField("description", "pixCode.R16");
  }
  const body = [
    tlv("00", "01"),
    tlv("26", pix),
    tlv("52", "0000"),
    tlv("53", "986"),
    amount === null ? "" : tlv("54", amount),
    tlv("58", "BR"),
    tlv("59", fields.merchantName),
    tlv("60", fields.merchantCity),
    tlv("62", tlv("05", fields.txid ?? NO_TXID)),
    "6304",
  ].join("");
  return body + crc16(body);
}
