import { cid10Cid10 as rows } from "../generated/cid10Cid10.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";

/** One CID-10 code, as {@link get} returns it. The three flags are `null` when the source leaves them empty. */
export interface Cid10Info {
  /** The canonical code, 3 or 4 characters, e.g. `A000`. */
  readonly code: string;
  readonly description: string;
  readonly classif: string | null;
  readonly restrSexo: string | null;
  readonly causaObito: string | null;
}

const SHAPE: Shape = {
  separators: ". ",
  upper: true,
  pattern: /^[A-Z][0-9]{2}[0-9]?$/u,
  rule: "cid10.R1",
  steps: {
    symbol: "cid10.R2",
    alphabet: "cid10.R1",
    length: "cid10.R1",
    chars: /[A-Z0-9]/u,
    size: 4,
  },
};

/**
 * Tells whether the value is a code of the CID-10 list (edition V2008): a 4-character subcategory or a
 * 3-character category with no subdivision. Never throws because of the value.
 */
export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && rows.some(([code]) => code === s);
}

/** Formats as `AAA.D` for 4 characters and `AAA` for 3. Does not check the list. Throws `invalid_input` for a wrong shape. */
export function format(value: string): string {
  const s = canonicalOrThrow("cid10.format", value, SHAPE);
  return s.length === 4 ? `${s.slice(0, 3)}.${s.slice(3)}` : s;
}

/** The canonical form, `AAA` or `AAAD`, with no dot. Throws `invalid_input` for a wrong shape. Does not check the list. */
export function parse(value: string): string {
  return canonicalOrThrow("cid10.parse", value, SHAPE);
}

/** The record of a code in the list, or `null` if the code is absent or malformed (C-NULL-1). */
export function get(value: string): Cid10Info | null {
  const s = canonical(value, SHAPE);
  const row = rows.find(([code]) => code === s);
  if (row === undefined) {
    return null;
  }
  return {
    code: row[0],
    description: row[1],
    classif: row[2],
    restrSexo: row[3],
    causaObito: row[4],
  };
}
