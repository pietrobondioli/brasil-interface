import { BrasilInterfaceError } from "./errors.js";

/** What normalisation keeps of one identifier, and the canonical form it must match (C-NORM-2..6). */
export interface Shape {
  /** Characters removed anywhere in the value (C-NORM-3). */
  readonly separators: string;
  /** Fold ASCII a-z to upper case before the check (C-NORM-5). */
  readonly upper: boolean;
  /** The canonical form, checked after folding. Use `[0-9]` for digits (C-NORM-4). */
  readonly pattern: RegExp;
  /** The domain's shape rule, e.g. `cpf.R1`, given on `invalid_input`. */
  readonly rule: string;
  /** Which rule each step breaks, when the domain names them. Without it every wrong shape gives `rule`. */
  readonly steps?: Steps;
  /** The rule of a wrong value, for a domain that orders its own checks (iban). Gets the folded value, undefined when over the cap. */
  readonly broken?: (s: string | undefined) => string;
}

/** The rules of the three normalisation steps a wrong shape can break, checked in this order. */
export interface Steps {
  /** A character that is neither a letter, a digit nor a separator (C-NORM-3). */
  readonly symbol: string;
  /** A letter or digit outside `chars`, the alphabet after folding (C-NORM-4). */
  readonly alphabet: string;
  /** A length other than `size` (C-NORM-7), and a value that is not a string or is over the cap (C-NORM-1, C-NORM-8). */
  readonly length: string;
  /** One allowed character, e.g. `/[0-9]/u`. Tested once per character, so it must not be global. */
  readonly chars: RegExp;
  /** The length of the canonical form, when a value of the right alphabet can have another length. */
  readonly size?: number;
}

const MAX_CODE_POINTS = 256; // C-NORM-8

// Unicode White_Space (C-NORM-2), listed on purpose: String.prototype.trim also strips U+FEFF.
const WS = "\\t-\\r \\u0085\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000";
// The lookbehind starts a trailing run at its first space only. Without it a long run inside the text takes quadratic time.
const TRIM = new RegExp(`^[${WS}]+|(?<![${WS}])[${WS}]+$`, "gu");
const SPACES = new RegExp(`[${WS}]+`, "gu");

/** `s` without the C-NORM-2 spaces at its ends. */
export function trim(s: string): string {
  return s.replace(TRIM, "");
}

/** `trim`, then each run of spaces becomes one U+0020. */
export function collapse(s: string): string {
  return trim(s).replace(SPACES, " ");
}

/** `value` trimmed, or undefined when it is not a string or is over the cap (C-NORM-1, C-NORM-8). */
export function bounded(value: unknown): string | undefined {
  if (typeof value !== "string") {
    return undefined;
  }
  if (value.length > MAX_CODE_POINTS && [...value].length > MAX_CODE_POINTS) {
    return undefined;
  }
  return trim(value);
}

/** `value` trimmed with no cap, or undefined when it is not a string. For region and UF, which are not identifiers (C-NORM-8). */
export function trimmed(value: unknown): string | undefined {
  return typeof value === "string" ? trim(value) : undefined;
}

/** The accented letters that fold, by base letter (C-NORM-10). */
const ACCENTS = { a: "áàâãäÁÀÂÃÄ", c: "çÇ", e: "éêÉÊ", i: "íÍ", o: "óôõÓÔÕ", u: "úüÚÜ" };
const BASE = new Map(
  Object.entries(ACCENTS).flatMap(([base, letters]) => [...letters].map((c) => [c, base] as const)),
);

/** A name in the form names are compared in: trimmed, one space between words, no accents, ASCII lower case (C-NORM-10). Undefined when `value` is not a string or is over the cap. */
export function foldedName(value: unknown): string | undefined {
  const s = bounded(value);
  if (s === undefined) {
    return undefined;
  }
  return [...collapse(s).replace(/[A-Z]/gu, (c) => c.toLowerCase())]
    .map((c) => BASE.get(c) ?? c)
    .join("");
}

// Every character that is not an ASCII letter or digit (C-NORM-3). Separators are gone by now.
const SYMBOL = /[^0-9A-Za-z]/u;

/** The value trimmed, without separators and with ASCII a-z folded, or undefined when it is not a string or is over the cap. */
function folded(value: unknown, shape: Shape): string | undefined {
  const text = bounded(value);
  if (text === undefined) {
    return undefined;
  }
  const bare = [...text].filter((c) => !shape.separators.includes(c)).join("");
  return shape.upper ? bare.replace(/[a-z]/gu, (c) => c.toUpperCase()) : bare;
}

/**
 * The canonical form of `value`, or undefined when it is not a string, is longer than 256 code
 * points, or does not match the shape. Never throws.
 */
export function canonical(value: unknown, shape: Shape): string | undefined {
  const s = folded(value, shape);
  return s !== undefined && shape.pattern.test(s) ? s : undefined;
}

/** The rule a value of the wrong shape breaks: the first of the steps in `shape.steps` that fails, else `shape.rule`. */
function brokenRule(s: string | undefined, shape: Shape): string {
  const { steps } = shape;
  if (shape.broken !== undefined) {
    return shape.broken(s);
  }
  if (steps === undefined) {
    return shape.rule;
  }
  if (s === undefined) {
    return steps.length;
  }
  if (SYMBOL.test(s)) {
    return steps.symbol;
  }
  if ([...s].some((c) => !steps.chars.test(c))) {
    return steps.alphabet;
  }
  return [...s].length === steps.size ? shape.rule : steps.length;
}

/** `canonical`, or `invalid_input` naming the function and the rule the value breaks. */
export function canonicalOrThrow(fn: string, value: unknown, shape: Shape): string {
  const s = folded(value, shape);
  if (s !== undefined && shape.pattern.test(s)) {
    return s;
  }
  throw new BrasilInterfaceError("invalid_input", fn, `${fn}: value has the wrong shape`, {
    rule: brokenRule(s, shape),
  });
}
