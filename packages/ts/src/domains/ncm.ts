import { mask } from "../digits.js";
import { BrasilInterfaceError } from "../errors.js";
import { ncmNcm as rows } from "../generated/ncmNcm.js";
import { bounded, canonical, canonicalOrThrow, type Shape } from "../normalise.js";

// C-NORM-3: the ASCII space is a separator anywhere, and the dot is one only in its printed places (DEC-244).
const SHAPE: Shape = { separators: ". ", upper: false, pattern: /^[0-9]{8}$/u, rule: "ncm.R1" };
const R3 = "ncm.R3";
/** The printed places of the dots in NNNN.NN.NN, counted in characters. */
const PRINTED_DOTS = [4, 7];
const CODE_LENGTH = 8;

const ITEMS: ReadonlySet<string> = new Set(rows.map(([code]) => code));

/**
 * Whether a dot of a complete code (eight characters once the spaces and dots are removed) is outside its
 * printed places (R3). A value of another length is judged by its length (R1). Spaces do not count.
 */
function dotOutOfPlace(value: unknown): boolean {
  const text = bounded(value);
  if (text === undefined) {
    return false;
  }
  const chars = [...text.split(" ").join("")];
  const dots = chars.flatMap((c, i) => (c === "." ? [i] : []));
  const complete = chars.length - dots.length === CODE_LENGTH;
  const printed =
    dots.length === PRINTED_DOTS.length && dots.every((at, n) => at === PRINTED_DOTS[n]);
  return complete && dots.length > 0 && !printed;
}

/** The eight digits of the value, or undefined when it has the wrong shape (R1, R3). Never throws. */
function digits(value: unknown): string | undefined {
  return dotOutOfPlace(value) ? undefined : canonical(value, SHAPE);
}

/** The eight digits, or `invalid_input` naming the function and the rule the value breaks (R3, else R1). */
function digitsOrThrow(fn: string, value: unknown): string {
  if (dotOutOfPlace(value)) {
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value has the wrong shape`, {
      rule: R3,
    });
  }
  return canonicalOrThrow(fn, value, SHAPE);
}

/** Whether the value is one of the 10,516 items of the Siscomex file, after R1 and R3 (R2). */
export function isValid(value: string): boolean {
  const s = digits(value);
  return s !== undefined && ITEMS.has(mask("dddd.dd.dd", s));
}

/** Formats the item as `NNNN.NN.NN` (R3). Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape. */
export function format(value: string): string {
  return mask("dddd.dd.dd", digitsOrThrow("ncm.format", value));
}

/** Returns the eight digits (R3). Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape. */
export function parse(value: string): string {
  return digitsOrThrow("ncm.parse", value);
}
