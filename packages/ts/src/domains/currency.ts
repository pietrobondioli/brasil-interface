import { BrasilInterfaceError } from "../errors.js";
import { bounded } from "../normalise.js";
import { choiceOf, rejectUndeclared } from "../options.js";

/** Options for {@link convertToWords}. */
export interface ConvertToWordsOptions {
  /** Spelling of 14: `"quatorze"` (default) or `"catorze"` (currency.R13). */
  fourteen?: "quatorze" | "catorze";
}

/** An amount: whole reais with no leading zeros, and two digits of centavos. */
interface Amount {
  readonly whole: string;
  readonly cents: string;
}

const UNITS =
  " um dois três quatro cinco seis sete oito nove dez onze doze treze quatorze quinze dezesseis dezessete dezoito dezenove".split(
    " ",
  );
const TENS = "  vinte trinta quarenta cinquenta sessenta setenta oitenta noventa".split(" ");
const HUNDREDS =
  " cento duzentos trezentos quatrocentos quinhentos seiscentos setecentos oitocentos novecentos".split(
    " ",
  );
/** One of each class of three digits, and what follows the words of any other count. */
const CLASSES = [
  ["um bilhão", " bilhões"],
  ["um milhão", " milhões"],
  ["mil", " mil"],
  ["um", ""],
] as const;
const MAX_DIGITS = 12; // R16: below one trillion
const AMOUNT = /^0*(?<whole>[0-9]+)(?:\.(?<cents>[0-9]{1,2}))?$/u;
const THOUSANDS = /\B(?=(?:[0-9]{3})+$)/gu;
const DISPLAY = /^(?:R\$ )?(?<whole>[0-9]{1,3}(?:\.[0-9]{3})+|[0-9]+),(?<cents>[0-9]{2})$/u;
const GROUPED = /^(?:R\$ )?[0-9.]+,[0-9]{2}$/u;
const LEADING_ZEROS = /^0+(?=[0-9])/u;
const DOTS = /\./gu;

/** The amount of a decimal string (R1, R2, R14, R19), or `invalid_input`. */
function amountOf(fn: string, value: unknown): Amount {
  const match = AMOUNT.exec(bounded(value) ?? "");
  if (match === null) {
    throw new BrasilInterfaceError(
      "invalid_input",
      fn,
      `${fn}: value is not an amount like 1234.5`,
      { rule: "currency.R1" },
    );
  }
  const { whole = "", cents = "" } = match.groups as Partial<Amount>;
  return { whole, cents: cents.padEnd(2, "0") };
}

/** 1 to 999 in words, `fourteen` being the word for 14. */
function smallWords(n: number, fourteen: string): string {
  if (n === 100) {
    return "cem";
  }
  const words = n >= 100 ? [HUNDREDS[Math.floor(n / 100)]] : [];
  const rest = n % 100;
  if (rest === 14) {
    words.push(fourteen);
  } else if (rest >= 20) {
    words.push(TENS[Math.floor(rest / 10)], UNITS[rest % 10]);
  } else {
    words.push(UNITS[rest]);
  }
  return words.filter((w) => w !== "").join(" e ");
}

/** A whole number of reais in words, from 1 (R9 to R13). */
function wholeWords(whole: string, fourteen: string): string {
  const padded = whole.padStart(MAX_DIGITS, "0");
  let words = "";
  for (const [i, [one, many]] of CLASSES.entries()) {
    const end = 3 * i + 3;
    const n = Number(padded.slice(end - 3, end));
    if (n > 0) {
      const isLast = Number(padded.slice(end)) === 0;
      const joiner = isLast && (n < 100 || n % 100 === 0) ? " e " : " ";
      words += words === "" ? "" : joiner;
      words += n === 1 ? one : `${smallWords(n, fourteen)}${many}`;
    }
  }
  return padded.endsWith("000000") ? `${words} de` : words;
}

/**
 * Display form of the amount: `R$ 1.234,56`. Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the wrong shape.
 */
export function format(value: string): string {
  const { whole, cents } = amountOf("currency.format", value);
  return `R$ ${whole.replace(THOUSANDS, ".")},${cents}`;
}

/**
 * Amount in words, in reais and centavos. Throws {@link BrasilInterfaceError} (`invalid_input` or `out_of_range`) for a value that cannot be written out.
 */
export function convertToWords(value: string, options?: ConvertToWordsOptions): string {
  const fn = "currency.convertToWords";
  rejectUndeclared(fn, ["fourteen"], options);
  const fourteen = choiceOf(fn, "fourteen", options?.fourteen, ["quatorze", "catorze"]);
  const { whole, cents } = amountOf(fn, value);
  if (whole.length > MAX_DIGITS) {
    throw new BrasilInterfaceError("out_of_range", fn, `${fn}: value is one trillion or more`, {
      rule: "currency.R16",
    });
  }
  const parts: string[] = [];
  if (whole !== "0") {
    parts.push(`${wholeWords(whole, fourteen)} ${whole === "1" ? "real" : "reais"}`);
  }
  if (cents !== "00") {
    parts.push(`${smallWords(Number(cents), fourteen)} ${cents === "01" ? "centavo" : "centavos"}`);
  }
  return parts.join(" e ") || "zero reais";
}

/**
 * The canonical form of a display amount (R20 to R23): `R$ 1.234,56` is `1234.56`. Throws {@link BrasilInterfaceError}
 * (`invalid_input`) for any other text, a value over 256 code points included (C-NORM-8, R23).
 */
export function parse(value: string): string {
  const fn = "currency.parse";
  if (typeof value !== "string") {
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value is not text`, {
      rule: "currency.R20",
    });
  }
  const s = bounded(value);
  if (s === undefined) {
    throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value is over 256 code points`, {
      rule: "currency.R23",
    });
  }
  const match = DISPLAY.exec(s);
  if (match === null) {
    let rule = "currency.R20";
    if (GROUPED.test(s)) {
      rule = "currency.R21";
    }
    if (s.includes("-")) {
      rule = "currency.R23";
    }
    throw new BrasilInterfaceError(
      "invalid_input",
      fn,
      `${fn}: value is not an amount like R$ 1.234,56`,
      { rule },
    );
  }
  const { whole = "", cents = "" } = match.groups as { whole?: string; cents?: string };
  return `${whole.replace(DOTS, "").replace(LEADING_ZEROS, "")}.${cents}`;
}
