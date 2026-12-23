import { cboCbo as rows } from "../generated/cboCbo.js";
import { BrasilInterfaceError } from "../errors.js";
import { bounded } from "../normalise.js";

/** One occupation of the CBO 2002 list, as {@link get} returns it. */
export interface CboInfo {
  /** The six-digit code, e.g. `010105`. */
  readonly code: string;
  /** The title as the MTE prints it. */
  readonly title: string;
}

const R1 = "cbo.R1";
const R2 = "cbo.R2";
const ALNUM = /[\p{L}\p{N}]/u;
const DIGIT = /^[0-9]$/;
/** The printed form NNNN-NN has its hyphen at index 4 (cbo.R2, DEC-122). */
const HYPHEN_AT = 4;

type Check = { readonly ok: string } | { readonly rule: string };

/**
 * The six digits of `value`, or the rule it breaks. The cap and the type come first (R1). Then a symbol (R2):
 * the hyphen counts only at index 4. Then a letter, a non-ASCII digit or a wrong length (R1). The ASCII space
 * is a separator anywhere (C-NORM-3).
 */
function check(value: unknown): Check {
  const text = bounded(value);
  if (text === undefined) {
    return { rule: R1 };
  }
  const chars = [...text.split(" ").join("")];
  if (chars.some((c, i) => (c === "-" ? i !== HYPHEN_AT : !ALNUM.test(c)))) {
    return { rule: R2 };
  }
  const bare = chars.filter((c) => c !== "-");
  if (bare.length !== 6 || !bare.every((c) => DIGIT.test(c))) {
    return { rule: R1 };
  }
  return { ok: bare.join("") };
}

/** The six digits, or `invalid_input` naming the function and the rule the value breaks. */
function digitsOrThrow(fn: string, value: unknown): string {
  const c = check(value);
  if ("ok" in c) {
    return c.ok;
  }
  throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value has the wrong shape`, {
    rule: c.rule,
  });
}

/**
 * Tells whether the value is one of the 2,694 codes of the CBO 2002 list. Never throws because of the value.
 */
export function isValid(value: string): boolean {
  const c = check(value);
  return "ok" in c && rows.some(([code]) => code === c.ok);
}

/** Formats as `NNNN-NN`, the printed form. Does not check the list. Throws `invalid_input` for a wrong shape. */
export function format(value: string): string {
  const s = digitsOrThrow("cbo.format", value);
  return `${s.slice(0, HYPHEN_AT)}-${s.slice(HYPHEN_AT)}`;
}

/** The canonical form, six digits with no hyphen. Throws `invalid_input` for a wrong shape. Does not check the list. */
export function parse(value: string): string {
  return digitsOrThrow("cbo.parse", value);
}

/** The record of a code in the list, or `null` if the code is absent or malformed (C-NULL-1). */
export function get(value: string): CboInfo | null {
  const c = check(value);
  if (!("ok" in c)) {
    return null;
  }
  const row = rows.find(([code]) => code === c.ok);
  return row === undefined ? null : { code: row[0], title: row[1] };
}
