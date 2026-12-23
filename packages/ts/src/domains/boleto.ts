import { DIGITS, mask, mod11, randomChars, valueAt, weightedSum } from "../digits.js";
import { BrasilInterfaceError, badArgument, type ErrorKind } from "../errors.js";
import { dayOf, inRange, isoDate, parseDay } from "../isoDate.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { flagOf, isAbsent, rejectUndeclared } from "../options.js";

/** Options for {@link getInfo}. */
export interface GetInfoOptions {
  /** Reference date, `YYYY-MM-DD`. A date that does not exist raises `invalid_argument` (boleto.R23). */
  asOf?: string;
}

/** Options for {@link generate}. */
export interface GenerateOptions {
  /** Return the masked digitable line (47 digits) instead of the 44-digit barcode. Default `false`. */
  formatted?: boolean;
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

// A barcode (44 digits) or a payment line (47 or 48 digits). The layout rules (R3, R8) come after the shape.
const SHAPE: Shape = {
  separators: ".- ",
  upper: false,
  pattern: /^[0-9]{44}(?:[0-9]{3,4})?$/u,
  rule: "boleto.R1",
  steps: { symbol: "boleto.R2", alphabet: "boleto.R2", length: "boleto.R1", chars: /[0-9]/u },
};
const BARCODE = 44;
const BANK_LINE = 47;
const SLIP_LINE = 48;
/** The three fields of a bancario line that end in a check digit, as [start, end] (R6). */
const BANK_FIELDS = [
  [0, 10],
  [10, 21],
  [21, 32],
] as const;
const LEADING_ZEROS = /^0+(?=[0-9])/u;
const SLIP_BLOCKS = [0, 12, 24, 36]; // the 48-digit line: four blocks of 12 (11 digits and a check)
const SLIP_BARCODE_BLOCKS = [0, 11, 22, 33]; // the 44-digit barcode: four blocks of 11
const BANK_FIRST = "01234567"; // R26: a bancario barcode does not start with 8; no 9, so the bank is never 988 (R17)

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

/** The check of the arrecadacao blocks: mod 10 for identifiers 6 and 7, mod 11 for 8 and 9 (R8, R10). */
function blockCheck(s: string): (part: string) => number {
  return "67".includes(s.charAt(2)) ? mod10 : (part: string): number => mod11(cyclicSum(part));
}

/** The DAC of a bancario barcode, from the 43 digits around it: 1 where mod 11 gives 0 (R4). */
function bankDac(s: string): number {
  return mod11(cyclicSum(s)) || 1;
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

/** The rule of a line whose layout breaks (R3), or of an arrecadacao identifier not 6 to 9 (R8). */
function kindRule(s: string): string | undefined {
  const slip = s.startsWith("8");
  if (s.length === (slip ? BANK_LINE : SLIP_LINE)) {
    return "boleto.R3";
  }
  return slip && !"6789".includes(s.charAt(2)) ? "boleto.R8" : undefined;
}

/** The rule of the first check digit that is wrong (R4, R5, R9, R10), or undefined when all match. */
function wrongDigitRule(s: string): string | undefined {
  const barcode = barcodeOf(s);
  const bank = !s.startsWith("8");
  const dvAt = bank ? 4 : 3;
  const rest = barcode.slice(0, dvAt) + barcode.slice(dvAt + 1);
  const dv = valueAt(barcode, dvAt);
  if (bank) {
    const fields = s.length === BANK_LINE ? BANK_FIELDS.map(([a, b]) => s.slice(a, b)) : [];
    if (bankDac(rest) !== dv) {
      return "boleto.R4";
    }
    return partsOk(fields, mod10) ? undefined : "boleto.R5";
  }
  const blocks = s.length === SLIP_LINE ? SLIP_BLOCKS.map((at) => s.slice(at, at + 12)) : [];
  const check = blockCheck(s);
  if (check(rest) !== dv) {
    return "boleto.R9";
  }
  return partsOk(blocks, check) ? undefined : "boleto.R10";
}

/** The 44 digits of a barcode: `invalid_input` for the wrong shape (R1, R2), or for a payment line (R15). */
function barcodeOrThrow(fn: string, value: unknown): string {
  const s = canonicalOrThrow(fn, value, SHAPE);
  if (s.length !== BARCODE) {
    throw fail("invalid_input", "boleto.R15", "value is a payment line, not a barcode", fn);
  }
  return s;
}

/** Digits of centavos as an amount with two decimal places (R16, R22). */
function amountOf(cents: string): string {
  return `${cents.slice(0, -2).replace(LEADING_ZEROS, "")}.${cents.slice(-2)}`;
}

function fail(kind: ErrorKind, rule: string, message: string, fn = FN): BrasilInterfaceError {
  return new BrasilInterfaceError(kind, fn, `${fn}: ${message}`, { rule });
}

/** The due date of a factor (R13, R18 to R20): the one in the 9000 days that start at `from`. */
function dueDate(factor: number, from: number): string | null {
  if (factor === 0) {
    return null;
  }
  if (factor < 1000) {
    throw fail("invalid_input", "boleto.R20", "the due-date factor is not 0000 or 1000 to 9999");
  }
  const first = from - BASE;
  const day = from + ((((factor - first) % CYCLE) + CYCLE) % CYCLE);
  if (!inRange(day)) {
    throw badArgument(
      FN,
      "asOf",
      "boleto.R19",
      "asOf puts the due date outside years 0001 to 9999",
    );
  }
  return isoDate(day);
}

/** The first day of the window a due date is in: around `asOf`, or the last known cycle (R19). */
function windowStart(asOf: unknown): number {
  if (isAbsent(asOf)) {
    return RESTART;
  }
  const day = parseDay(asOf);
  if (day === undefined) {
    throw badArgument(FN, "asOf", "C-OPT-2", "asOf is not an ISO date");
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
export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && kindRule(s) === undefined && wrongDigitRule(s) === undefined;
}

/**
 * Returns the 44-digit barcode. Checks the shape only, not the check digits.
 * Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape, and for a payment line (R15).
 */
export function parse(value: string): string {
  return barcodeOrThrow("boleto.parse", value);
}

/**
 * Type, bank, currency, due date, amount and free field of a valid slip. Throws for an invalid value.
 */
export function getInfo(value: string, options?: GetInfoOptions): BoletoInfo {
  rejectUndeclared(FN, ["asOf"], options);
  const from = windowStart(options?.asOf);
  const s = canonicalOrThrow(FN, value, SHAPE);
  const kind = kindRule(s);
  if (kind !== undefined) {
    throw fail("invalid_input", kind, "value is not a barcode or a payment line");
  }
  const digits = wrongDigitRule(s);
  if (digits !== undefined) {
    throw fail("invalid_check_digit", digits, "check digits do not match");
  }
  const barcode = barcodeOf(s);
  if (barcode.startsWith("8")) {
    return slipInfo(barcode);
  }
  const bankCode = barcode.slice(0, 3);
  if (bankCode === "988") {
    throw fail("unsupported", "boleto.R17", "the fields of bank 988 are on hold");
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

/** The masked digitable line of a barcode: the bancario layout (R25), or four blocks of an arrecadacao (R24, R25). */
function ldOf(s: string): string {
  if (s.startsWith("8")) {
    const check = blockCheck(s);
    return SLIP_BARCODE_BLOCKS.map((at) => {
      const block = s.slice(at, at + 11);
      return `${block}-${check(block)}`;
    }).join(" ");
  }
  const [a = "", b = "", c = ""] = [
    s.slice(0, 4) + s.slice(19, 24),
    s.slice(24, 34),
    s.slice(34, 44),
  ].map((field) => field + mod10(field));
  return `${mask("ddddd.ddddd", a)} ${mask("ddddd.dddddd", b)} ${mask("ddddd.dddddd", c)} ${s.charAt(4)} ${s.slice(5, 19)}`;
}

/**
 * Returns the masked digitable line of a 44-digit barcode (boleto.R24, R25). Checks the shape only, not the check
 * digits. Throws {@link BrasilInterfaceError} (`invalid_input`) for a digitable line or a value of the wrong shape,
 * and for an arrecadacao identifier outside 6 to 9 (R8).
 */
export function format(value: string): string {
  const s = barcodeOrThrow("boleto.format", value);
  const rule = kindRule(s);
  if (rule !== undefined) {
    throw fail(
      "invalid_input",
      rule,
      "the identifier of an arrecadacao barcode is not 6 to 9",
      "boleto.format",
    );
  }
  return ldOf(s);
}

/**
 * Generates a random bancario barcode of 44 digits, or its masked line with `formatted`. **Test data only**: the
 * result passes {@link isValid}. The bank code never starts with 8 (R26); the DAC is computed (R4).
 */
export function generate(options?: GenerateOptions): string {
  rejectUndeclared("boleto.generate", ["formatted"], options);
  const formatted = flagOf("boleto.generate", "formatted", options?.formatted);
  const body =
    randomChars(1, BANK_FIRST) +
    randomChars(2, DIGITS) +
    "9" +
    randomChars(1, "123456789") +
    randomChars(38, DIGITS);
  const barcode = `${body.slice(0, 4)}${bankDac(body)}${body.slice(4)}`;
  return formatted ? ldOf(barcode) : barcode;
}
