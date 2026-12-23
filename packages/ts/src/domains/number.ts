import { BrasilInterfaceError } from "../errors.js";
import { bounded } from "../normalise.js";
import { choiceOf, rejectUndeclared } from "../options.js";

/** Options for {@link convertToWords}. */
export interface ConvertToWordsOptions {
  /** `"feminine"` changes "um", "dois" and the hundreds in the units and mil classes (number.R8). */
  gender?: "masculine" | "feminine";
  /** Spelling of 14: `"quatorze"` (default) or `"catorze"` (number.R9). */
  fourteen?: "quatorze" | "catorze";
}

const UNITS = [
  "",
  "um",
  "dois",
  "três",
  "quatro",
  "cinco",
  "seis",
  "sete",
  "oito",
  "nove",
  "dez",
  "onze",
  "doze",
  "treze",
  "",
  "quinze",
  "dezesseis",
  "dezessete",
  "dezoito",
  "dezenove",
];
const TENS = [
  "",
  "",
  "vinte",
  "trinta",
  "quarenta",
  "cinquenta",
  "sessenta",
  "setenta",
  "oitenta",
  "noventa",
];
const HUNDREDS = [
  "",
  "cento",
  "duzentos",
  "trezentos",
  "quatrocentos",
  "quinhentos",
  "seiscentos",
  "setecentos",
  "oitocentos",
  "novecentos",
];
const HUNDREDS_FEMININE = [
  "",
  "cento",
  "duzentas",
  "trezentas",
  "quatrocentas",
  "quinhentas",
  "seiscentas",
  "setecentas",
  "oitocentas",
  "novecentas",
];
/** The classes from the largest: each power of ten, and its scale words (number.R4, R7). The units have none. */
const CLASSES = [
  { power: 1e9, one: "um bilhão", plural: " bilhões" },
  { power: 1e6, one: "um milhão", plural: " milhões" },
  { power: 1e3, one: "mil", plural: " mil" },
  { power: 1, one: "", plural: "" },
];
const MAX_DIGITS = 12; // number.R10: below 10^12
const DIGITS = /^[0-9]+$/u;
const LEADING_ZEROS = /^0+(?=[0-9])/u;

/** The word at `i` of a table whose indexes the callers keep in range (digits 0 to 9, units 0 to 19). */
function wordOf(table: readonly string[], i: number): string {
  return table[i] as string;
}

/** One word for 1 to 19, `fourteen` being the word for 14 (number.R5, R8, R9). */
function unitWord(n: number, feminine: boolean, fourteen: string): string {
  if (n === 14) {
    return fourteen;
  }
  if (feminine && n === 1) {
    return "uma";
  }
  if (feminine && n === 2) {
    return "duas";
  }
  return wordOf(UNITS, n);
}

/** A class of value 1 to 999 in words (number.R5). */
function classWords(value: number, feminine: boolean, fourteen: string): string {
  if (value === 100) {
    return "cem";
  }
  const parts: string[] = [];
  const hundreds = Math.floor(value / 100);
  const rest = value % 100;
  if (hundreds > 0) {
    parts.push(wordOf(feminine ? HUNDREDS_FEMININE : HUNDREDS, hundreds));
  }
  if (rest >= 20) {
    parts.push(wordOf(TENS, Math.floor(rest / 10)));
    if (rest % 10 > 0) {
      parts.push(unitWord(rest % 10, feminine, fourteen));
    }
  } else if (rest > 0) {
    parts.push(unitWord(rest, feminine, fourteen));
  }
  return parts.join(" e ");
}

/** The words of a whole number from 1 to 10^12 - 1, with the joins of number.R6. */
function wordsOf(n: number, gender: string, fourteen: string): string {
  const classes: { value: number; text: string }[] = [];
  for (const { power, one, plural } of CLASSES) {
    const value = Math.floor(n / power) % 1000;
    if (value > 0) {
      const feminine = gender === "feminine" && power <= 1e3;
      const words = classWords(value, feminine, fourteen);
      classes.push({ value, text: value === 1 && one !== "" ? one : `${words}${plural}` });
    }
  }
  return classes.reduce((words, { value, text }, k) => {
    if (k === 0) {
      return text;
    }
    const last = k === classes.length - 1;
    const joiner = last && (value < 100 || value % 100 === 0) ? " e " : " ";
    return words + joiner + text;
  }, "");
}

/**
 * The whole number in Brazilian Portuguese words, in lower case: `1205` is `mil duzentos e cinco`. Throws
 * {@link BrasilInterfaceError} (`invalid_input` or `out_of_range`) for a value that cannot be written out.
 */
export function convertToWords(value: string, options?: ConvertToWordsOptions): string {
  const fn = "number.convertToWords";
  rejectUndeclared(fn, ["gender", "fourteen"], options);
  const gender = choiceOf(fn, "gender", options?.gender, ["masculine", "feminine"]);
  const fourteen = choiceOf(fn, "fourteen", options?.fourteen, ["quatorze", "catorze"]);
  const trimmed = bounded(value);
  if (trimmed === undefined) {
    const rule = typeof value === "string" ? "number.R2" : "number.R1";
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value is not digits`, { rule });
  }
  if (!DIGITS.test(trimmed)) {
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value is not digits`, {
      rule: "number.R1",
    });
  }
  const digits = trimmed.replace(LEADING_ZEROS, "");
  if (digits.length > MAX_DIGITS) {
    throw new BrasilInterfaceError(
      "out_of_range",
      fn,
      `${fn}: value is ten to the twelfth or more`,
      {
        rule: "number.R10",
      },
    );
  }
  if (digits === "0") {
    return "zero";
  }
  return wordsOf(Number(digits), gender, fourteen);
}
