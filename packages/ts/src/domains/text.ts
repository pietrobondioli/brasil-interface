import { BrasilInterfaceError } from "../errors.js";

const MAX_CODE_POINTS = 256; // C-NORM-8, counted as given (DEC-271)
const LONE_SURROGATE = /\p{Cs}/u; // C-NORM-1: a valid pair is one code point, not Cs

// C-NORM-10: the letters of the table, with their upper-case pairs. Nothing else changes case (no `ı`, no `ß`).
const UPPER = new Map(
  [..."abcdefghijklmnopqrstuvwxyzáàâãäçéêíóôõúü"].map(
    (c, i) => [c, [..."ABCDEFGHIJKLMNOPQRSTUVWXYZÁÀÂÃÄÇÉÊÍÓÔÕÚÜ"][i]] as const,
  ),
);
// C-NORM-10: accents fold to the base letter, the same case. No Unicode normalisation (DEC-77).
const BASE = new Map(
  [..."áàâãäçéêíóôõúüÁÀÂÃÄÇÉÊÍÓÔÕÚÜ"].map(
    (c, i) => [c, [..."aaaaaceeiooouuAAAAACEEIOOOUU"][i]] as const,
  ),
);

/** The value as it came in, when it is a string of at most 256 code points (C-NORM-1, C-NORM-8). */
function textOf(fn: string, value: unknown): string {
  if (typeof value !== "string") {
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value is not a string`, {
      rule: "text.R5",
    });
  }
  if (value.length > MAX_CODE_POINTS && [...value].length > MAX_CODE_POINTS) {
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value is over 256 code points`, {
      rule: "text.R5",
    });
  }
  if (LONE_SURROGATE.test(value)) {
    // A lone surrogate is not text (C-NORM-1).
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value has a lone surrogate`, {
      rule: "text.R5",
    });
  }
  return value;
}

/**
 * The first letter in upper case, the rest unchanged: `josé da silva` is `José da silva`. Throws
 * {@link BrasilInterfaceError} (`invalid_input`) for a value over 256 code points or not a string (text.R5).
 */
export function capitalize(value: string): string {
  const s = textOf("text.capitalize", value);
  const [first] = [...s];
  if (first === undefined) {
    return s;
  }
  return (UPPER.get(first) ?? first) + s.slice(first.length);
}

/**
 * The value with the accents of Portuguese letters removed: `ação` is `acao`. Throws {@link BrasilInterfaceError}
 * (`invalid_input`) for a value over 256 code points or not a string (text.R5).
 */
export function removeAccents(value: string): string {
  return [...textOf("text.removeAccents", value)].map((c) => BASE.get(c) ?? c).join("");
}
