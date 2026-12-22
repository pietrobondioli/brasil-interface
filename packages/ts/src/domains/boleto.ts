import { mod11, valueAt, weightedSum } from "../digits.js";
import { BrasilInterfaceError, badArgument, type ErrorKind } from "../errors.js";
import { dayOf, inRange, isoDate, parseDay } from "../isoDate.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { rejectExtra, rejectUndeclared } from "../options.js";

/** Options for {@link getInfo}. */
export interface GetInfoOptions {
  /** Reference date, `YYYY-MM-DD`. A date that does not exist raises `invalid_argument` (boleto.R23). */
  asOf?: string;
}

/** What {@link getInfo} returns for a valid slip. Fields the slip type does not carry are `null`. */
export interface BoletoInfo {
  readonly type: string;
  readonly bankCode: string | null;
  readonly currency: string | null;
  readonly dueDate: string | null;
  readonly amount: string | null;
  readonly freeField: string;
  readonly segment: string | null;
  readonly valueType: string | null;
  readonly reference: string | null;
  readonly companyId: string | null;
}

/** A value of the right shape, as its 44-digit barcode, and whether its check digits match. */
interface Reading {
  readonly barcode: string;
  readonly digitsOk: boolean;
}

// R1, R3, R8: a barcode or a bancario line, or an arrecadacao barcode or line (first digit 8, third 6 to 9).
const SHAPE: Shape = {
  separators: ".- ",
  upper: false,
  pattern: /^(?:8[0-9][6-9][0-9]{41}(?:[0-9]{4})?|[0-79][0-9]{43}(?:[0-9]{3})?)$/u,
};
const BARCODE: Shape = { separators: ".- ", upper: false, pattern: /^[0-9]{44}$/u };
const BANK_LINE = 47;
const SLIP_LINE = 48;
/** The three fields of a bancario line that end in a check digit, as [start, end] (R6). */
const BANK_FIELDS = [
  [0, 10],
  [10, 21],
  [21, 32],
] as const;
const LEADING_ZEROS = /^0+(?=[0-9])/u;
const SLIP_BLOCKS = [0, 12, 24, 36];

const FN = "boleto.getInfo";
const BASE = dayOf("1997-10-07"); // factor 0 (R13)
const RESTART = dayOf("2025-02-22"); // factor 1000 again (R19)
const CYCLE = 9000;

/** Mod-10 digit, weights 2 and 1 from the right, products above 9 summed by their digits (R5, R9). */
function mod10(s: string): number {
  let sum = 0;
  for (let i = 0; i < s.length; i += 1) {
    const product = valueAt(s, s.length - 1 - i) * (i % 2 === 0 ? 2 : 1);
    sum += product > 9 ? product - 9 : product;
  }
  return (10 - (sum % 10)) % 10;
}

/** Weighted sum with weights 2 to 9 from the right, repeated (R4, R9). */
function cyclicSum(s: string): number {
  return weightedSum(
    s,
    Array.from({ length: s.length }, (_, i) => 2 + ((s.length - 1 - i) % 8)),
  );
}

/** Every part ends in the digit `check` gives for the rest of it. */
function partsOk(parts: readonly string[], check: (s: string) => number): boolean {
  return parts.every((p) => check(p.slice(0, -1)) === valueAt(p, p.length - 1));
}

/** The 44 digits of the barcode behind a line, or the barcode itself (R6, R10). */
function barcodeOf(s: string): string {
  if (s.length === SLIP_LINE) {
    return SLIP_BLOCKS.map((at) => s.slice(at, at + 11)).join("");
  }
  if (s.length === BANK_LINE) {
    return s.slice(0, 4) + s.slice(32) + s.slice(4, 9) + s.slice(10, 20) + s.slice(21, 31);
  }
  return s;
}

function read(value: unknown): Reading | undefined {
  const s = canonical(value, SHAPE);
  if (s === undefined) {
    return undefined;
  }
  const barcode = barcodeOf(s);
  const bank = !s.startsWith("8");
  const dvAt = bank ? 4 : 3;
  const rest = barcode.slice(0, dvAt) + barcode.slice(dvAt + 1);
  const dv = valueAt(barcode, dvAt);
  if (bank) {
    const fields = s.length === BANK_LINE ? BANK_FIELDS.map(([a, b]) => s.slice(a, b)) : [];
    // R4: where mod 11 gives 0 for the other digits, a bancario DAC is 1.
    const dac = mod11(cyclicSum(rest)) || 1;
    return { barcode, digitsOk: dac === dv && partsOk(fields, mod10) };
  }
  const blocks = s.length === SLIP_LINE ? SLIP_BLOCKS.map((at) => s.slice(at, at + 12)) : [];
  const check = "67".includes(s.charAt(2))
    ? mod10
    : (part: string): number => mod11(cyclicSum(part));
  return { barcode, digitsOk: check(rest) === dv && partsOk(blocks, check) };
}

/** Digits of centavos as an amount with two decimal places (R16, R22). */
function amountOf(cents: string): string {
  return `${cents.slice(0, -2).replace(LEADING_ZEROS, "")}.${cents.slice(-2)}`;
}

function fail(kind: ErrorKind, message: string): BrasilInterfaceError {
  return new BrasilInterfaceError(kind, FN, `${FN}: ${message}`);
}

/** The due date of a factor (R13, R18 to R20): the one in the 9000 days that start at `from`. */
function dueDate(factor: number, from: number): string | null {
  if (factor === 0) {
    return null;
  }
  if (factor < 1000) {
    throw fail("invalid_input", "the due-date factor is not 0000 or 1000 to 9999");
  }
  const first = from - BASE;
  const day = from + ((((factor - first) % CYCLE) + CYCLE) % CYCLE);
  if (!inRange(day)) {
    throw badArgument(FN, "asOf", "asOf puts the due date outside years 0001 to 9999");
  }
  return isoDate(day);
}

/** The first day of the window a due date is in: around `asOf`, or the last known cycle (R19). */
function windowStart(asOf: unknown): number {
  if (asOf === undefined) {
    return RESTART;
  }
  const day = parseDay(asOf);
  if (day === undefined) {
    throw badArgument(FN, "asOf", "asOf is not an ISO date");
  }
  return day - CYCLE / 2 + 1;
}

/** Fields of an arrecadacao barcode (R21, R22). */
function slipInfo(barcode: string): BoletoInfo {
  const segment = barcode.charAt(1);
  const valueType = barcode.charAt(2);
  const value = barcode.slice(4, 15);
  const isAmount = "68".includes(valueType);
  const companyEnd = segment === "6" ? 23 : 19;
  return {
    type: "arrecadacao",
    bankCode: null,
    currency: null,
    dueDate: null,
    amount: isAmount ? amountOf(value) : null,
    freeField: barcode.slice(companyEnd),
    segment,
    valueType,
    reference: isAmount ? null : value,
    companyId: barcode.slice(15, companyEnd),
  };
}

/**
 * Tells whether the value is a valid boleto: the form and the check digits of a bancário slip (44 or 47 digits)
 * or an arrecadação slip (44 or 48 digits). Never throws because of the value.
 */
export function isValid(value: string): boolean;
export function isValid(value: string, extra?: unknown): boolean {
  rejectExtra("boleto.isValid", extra);
  return read(value)?.digitsOk === true;
}

/** The barcode only, 44 digits; no check digit is checked (R15). */
/**
 * Returns the 44-digit barcode. Checks the shape only, not the check digits.
 * Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape.
 */
export function parse(value: string): string;
export function parse(value: string, extra?: unknown): string {
  rejectExtra("boleto.parse", extra);
  return canonicalOrThrow("boleto.parse", value, BARCODE);
}

/**
 * Type, bank, currency, due date, amount and free field of a valid slip. Throws for an invalid value.
 */
export function getInfo(value: string, options?: GetInfoOptions): BoletoInfo {
  rejectUndeclared(FN, ["asOf"], options);
  const from = windowStart(options?.asOf);
  const reading = read(value);
  if (reading === undefined) {
    throw fail("invalid_input", "value is not a barcode or a payment line");
  }
  if (!reading.digitsOk) {
    throw fail("invalid_check_digit", "check digits do not match");
  }
  const { barcode } = reading;
  if (barcode.startsWith("8")) {
    return slipInfo(barcode);
  }
  const bankCode = barcode.slice(0, 3);
  if (bankCode === "988") {
    throw fail("unsupported", "the fields of bank 988 are on hold");
  }
  return {
    type: "bancario",
    bankCode,
    currency: barcode.charAt(3),
    dueDate: dueDate(Number(barcode.slice(5, 9)), from),
    amount: amountOf(barcode.slice(9, 19)),
    freeField: barcode.slice(19),
    segment: null,
    valueType: null,
    reference: null,
    companyId: null,
  };
}
