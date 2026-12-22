import { BrasilInterfaceError, badArgument } from "../errors.js";
import { trim } from "../normalise.js";
import { isRecord, rejectExtra } from "../options.js";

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

/** A payload that passed every shape rule, and whether its CRC matches (R30). */
interface Reading {
  readonly info: PixCodeInfo;
  readonly crcOk: boolean;
}

const MAX_CHARS = 512; // R1, instead of the 256 of C-NORM-8
const GUI = "br.gov.bcb.pix";
const NO_TXID = "***";
const MAX_TEMPLATE = 99; // R16: a length has two digits
const CRC_LENGTH = 4;

const PRINTABLE = /^[ -~]+$/u; // R2
const FIELD = /^[0-9]{4}/u;
const AMOUNT = /^(?=.{1,13}$)(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?$/u; // R21, R22
/** What each root field must match when it is there (R6, R8, R10, R23 to R27). */
const ROOT: Readonly<Record<string, RegExp>> = {
  "00": /^01$/u,
  "01": /^.{2}$/u,
  "52": /^[0-9]{4}$/u,
  "53": /^986$/u,
  "54": AMOUNT,
  "58": /^BR$/u,
  "59": /^.{1,25}$/u,
  "60": /^.{1,15}$/u,
  "61": /^./u,
  "62": /^.{0,29}$/u,
  "63": /^[0-9A-F]{4}$/u,
};
const REQUIRED = ["00", "52", "53", "58", "59", "60", "62"]; // R7; 63 is read apart, being last
/** What each field of the Pix template must match (R14, R15, R17). */
const PIX: Readonly<Record<string, RegExp>> = {
  "01": /^.{1,77}$/u,
  "02": /^.{1,72}$/u,
  "25": /^(?![A-Za-z][A-Za-z0-9+.-]*:\/\/).{1,77}$/u,
};
/** What each field of `build` must match (R20 to R22, R24, R25, R33, R34). */
const INPUT: Readonly<Record<keyof PixCodeInput, RegExp>> = {
  pixKey: /^[!-~]{1,77}$/u,
  merchantName: /^[ -~]{1,25}$/u,
  merchantCity: /^[ -~]{1,15}$/u,
  amount: AMOUNT,
  txid: /^(?:\*{3}|[A-Za-z0-9]{1,25})$/u,
  description: /^[ -~]{1,72}$/u,
};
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

/** The fields of a payload or template by ID, in order; undefined on a bad layout or a repeated ID. */
function fieldsOf(text: string): Map<string, string> | undefined {
  const fields = new Map<string, string>();
  let at = 0;
  while (at < text.length) {
    const start = at + 4;
    const head = text.slice(at, start);
    const id = head.slice(0, 2);
    at = start + Number(head.slice(2));
    if (!FIELD.test(head) || at > text.length || fields.has(id)) {
      return undefined;
    }
    fields.set(id, text.slice(start, at));
  }
  return fields;
}

/** Every field `rules` names matches it, when it is there. */
function fieldsMatch(
  fields: ReadonlyMap<string, string>,
  rules: Readonly<Record<string, RegExp>>,
): boolean {
  return Object.entries(rules).every(([id, rule]) => {
    const value = fields.get(id);
    return value === undefined || rule.test(value);
  });
}

/** The one Pix template among fields 26 to 51 (R11, R12), or undefined. Every one of them needs a GUI. */
function pixTemplate(root: ReadonlyMap<string, string>): Map<string, string> | undefined {
  const templates = [...root]
    .filter(([id]) => id >= "26" && id <= "51")
    .map(([, v]) => fieldsOf(v));
  if (templates.some((t) => t?.get("00") === undefined)) {
    return undefined;
  }
  const pix = templates.filter((t) => t?.get("00")?.toLowerCase() === GUI);
  return pix.length === 1 ? pix[0] : undefined;
}

/** Reads a payload, or undefined when a shape rule fails (R1 to R29, R35). */
function read(value: unknown): Reading | undefined {
  const text = typeof value === "string" ? trim(value) : "";
  if (text.length > MAX_CHARS || !PRINTABLE.test(text)) {
    return undefined;
  }
  const root = fieldsOf(text);
  if (
    root === undefined ||
    [...root.keys()].at(-1) !== "63" ||
    REQUIRED.some((id) => !root.has(id)) ||
    !fieldsMatch(root, ROOT)
  ) {
    return undefined;
  }
  const txid = fieldsOf(root.get("62") as string)?.get("05");
  const pix = pixTemplate(root);
  if (!txid || pix === undefined || !(pix.has("01") || pix.has("25")) || !fieldsMatch(pix, PIX)) {
    return undefined;
  }
  return {
    info: {
      pixKey: pix.get("01") ?? null,
      url: pix.get("25") ?? null,
      description: pix.get("02") ?? null,
      amount: root.get("54") ?? null,
      txid,
      merchantName: root.get("59") as string,
      merchantCity: root.get("60") as string,
    },
    crcOk: crc16(text.slice(0, -CRC_LENGTH)) === text.slice(-CRC_LENGTH),
  };
}

/** `field` of `build` is wrong (R34). */
function badField(field: string): BrasilInterfaceError {
  return badArgument("pixCode.build", field, `bad ${field}`);
}

/**
 * Says whether the payload is a valid Pix BR Code: layout, mandatory fields, Pix GUI and CRC.
 * Never throws because of the value.
 */
export function isValid(value: string): boolean;
export function isValid(value: string, extra?: unknown): boolean {
  rejectExtra("pixCode.isValid", extra);
  return read(value)?.crcOk === true;
}

/**
 * Reads a valid Pix BR Code and returns its key or URL, amount, txid, name and city. Throws for an invalid value.
 */
export function getInfo(value: string): PixCodeInfo;
export function getInfo(value: string, extra?: unknown): PixCodeInfo {
  rejectExtra("pixCode.getInfo", extra);
  const fn = "pixCode.getInfo";
  const reading = read(value);
  if (reading === undefined) {
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value is not a Pix code`);
  }
  if (!reading.crcOk) {
    throw new BrasilInterfaceError("invalid_check_digit", fn, `${fn}: the CRC does not match`);
  }
  return reading.info;
}

/** Every field keeps its rule, and there is no other field (R34). */
function checkFields(fields: unknown): void {
  if (!isRecord(fields)) {
    throw badField("fields");
  }
  const unknown = Object.keys(fields).find((key) => !Object.hasOwn(INPUT, key));
  if (unknown !== undefined) {
    throw badField(unknown);
  }
  for (const [name, rule] of Object.entries(INPUT)) {
    const value: unknown = (fields as Partial<PixCodeInput>)[name as keyof PixCodeInput] ?? null;
    const absent = value === null && OPTIONAL.includes(name);
    if (!(absent || (typeof value === "string" && rule.test(value)))) {
      throw badField(name);
    }
  }
}

/** A static code (R31, R32). Nothing is trimmed, cut or changed (R34). */
/**
 * Builds a static Pix BR Code from the key, the name and the city, and from the amount, txid and description when given.
 * Throws {@link BrasilInterfaceError} (`invalid_argument`) for a field the record does not have.
 */
export function build(fields: PixCodeInput): string;
export function build(fields: PixCodeInput, extra?: unknown): string {
  rejectExtra("pixCode.build", extra);
  checkFields(fields);
  const { pixKey, merchantName, merchantCity } = fields;
  const amount = fields.amount ?? null;
  const description = fields.description ?? null;
  const pix =
    tlv("00", GUI) + tlv("01", pixKey) + (description === null ? "" : tlv("02", description));
  if (pix.length > MAX_TEMPLATE) {
    throw badField("description");
  }
  const body = [
    tlv("00", "01"),
    tlv("26", pix),
    tlv("52", "0000"),
    tlv("53", "986"),
    amount === null ? "" : tlv("54", amount),
    tlv("58", "BR"),
    tlv("59", merchantName),
    tlv("60", merchantCity),
    tlv("62", tlv("05", fields.txid ?? NO_TXID)),
    "6304",
  ].join("");
  return body + crc16(body);
}
