import { BrasilInterfaceError } from "../errors.js";
import { mask } from "../digits.js";
import { cnaeCnae as rows } from "../generated/cnaeCnae.js";
import { bounded } from "../normalise.js";

/** The record of a subclass, as {@link get} returns it (R4). */
export interface CnaeInfo {
  /** The seven-digit code. */
  readonly code: string;
  /** The description as the IBGE API serves it (R4). */
  readonly description: string;
}

const SEVEN = /^[0-9]{7}$/u;
const PRINTED = /^([0-9]{4})-([0-9])\/([0-9]{2})$/u; // the printed form NNNN-N/NN (R3)
const SYMBOL = /[!"#$%&'()*+,.:;<=>?@[\\\]^_`{|}~]/u; // ASCII symbols, not the hyphen and the slash
const OTHER = /[^0-9\/-]/u; // not a digit, hyphen or slash
const DASH_OR_SLASH = /[\/-]/u;
const BY_CODE: ReadonlyMap<string, string> = new Map(rows);

/** The seven digits of a value that satisfies R1 and R3, or undefined (C-NORM-2, -3, -8). */
function digits(value: unknown): string | undefined {
  const t = bounded(value);
  if (t === undefined) {
    return undefined;
  }
  const s = t.replace(/ /gu, "");
  if (SEVEN.test(s)) {
    return s;
  }
  const m = PRINTED.exec(s);
  return m === null ? undefined : m.slice(1).join("");
}

/** The rule a wrong value breaks, in the order of R6: a symbol, a non-digit, then the mask (DEC-211). */
function brokenRule(value: unknown): string {
  const t = bounded(value);
  if (t === undefined) {
    return "cnae.R1";
  }
  const s = t.replace(/ /gu, "");
  if (SYMBOL.test(s)) {
    return "cnae.R3";
  }
  if (OTHER.test(s)) {
    return "cnae.R1";
  }
  return DASH_OR_SLASH.test(s) ? "cnae.R3" : "cnae.R1";
}

function canonicalOrThrow(fn: string, value: unknown): string {
  const s = digits(value);
  if (s === undefined) {
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value has the wrong shape`, {
      rule: brokenRule(value),
    });
  }
  return s;
}

/** Whether the value is one of the 1,332 subclass codes of the list (R2). */
export function isValid(value: string): boolean {
  return get(value) !== null;
}

/** The record of a subclass, or `null` when the code is not in the list (C-NULL-1). Never throws. */
export function get(value: string): CnaeInfo | null {
  const s = digits(value);
  if (s === undefined) {
    return null;
  }
  const description = BY_CODE.get(s);
  return description === undefined ? null : { code: s, description };
}

/** Formats the code as `NNNN-N/NN` (R5). Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape. */
export function format(value: string): string {
  return mask("dddd-d/dd", canonicalOrThrow("cnae.format", value));
}

/** Returns the seven digits (R3), without checking the list. Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape. */
export function parse(value: string): string {
  return canonicalOrThrow("cnae.parse", value);
}
