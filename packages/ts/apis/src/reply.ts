import { BrasilInterfaceApiError } from "./errors.js";

/**
 * The key of a number's text, drawn once per process. A reply cannot write it, so an object with this key is a
 * number the client wrote (brasilApi.R18). The key is plain ASCII: it needs no escape in the JSON text.
 */
export const NUMBER_KEY = `number-${globalThis.crypto.randomUUID()}`;

/** The error for a reply body outside the shape the rules give (C-ERR-2, `upstream`). */
export function mismatch(fn: string): BrasilInterfaceApiError {
  return new BrasilInterfaceApiError("upstream", fn, `${fn}: the reply has an unknown shape`, {
    rule: "C-ERR-2",
  });
}

/** A JSON number as its text, with no exponent (brasilApi.R18). */
const DECIMAL = /^-?[0-9]+(?:\.[0-9]+)?$/u;
const POINT_END = /\.$/u;

/** A decimal with a point, without its trailing zeros and then its point: `13.50` is `13.5`, `13.0` is `13`. */
function shortDecimal(text: string): string {
  let end = text.length;
  while (text[end - 1] === "0") {
    end -= 1;
  }
  return text.slice(0, end).replace(POINT_END, "");
}

/** The text of a number that keeps its text (numbersAsText), or undefined for any other value. */
function numberText(value: unknown): string | undefined {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    return undefined;
  }
  const keys = Object.keys(value);
  const text = (value as Record<string, unknown>)[NUMBER_KEY];
  return keys.length === 1 && typeof text === "string" ? text : undefined;
}

/** One object of a reply. A field that is missing or has the wrong type is `upstream` (C-ERR-2). */
export class Item {
  private readonly fn: string;
  private readonly fields: Record<string, unknown>;

  constructor(fn: string, value: unknown) {
    if (typeof value !== "object" || value === null || Array.isArray(value)) {
      throw mismatch(fn);
    }
    this.fn = fn;
    this.fields = value as Record<string, unknown>;
  }

  item(name: string): Item {
    return new Item(this.fn, this.fields[name]);
  }

  text(name: string): string {
    return textOf(this.fn, this.fields[name]);
  }

  /** A text, or null when the reply sends null. */
  optText(name: string): string | null {
    const value = this.fields[name];
    return value === null ? null : textOf(this.fn, value);
  }

  /** The text of exactly `count` digits, once `drop` is removed; anything else is `upstream` (brasilApi.R4, R12, R14). */
  digits(name: string, count: number, drop?: RegExp): string {
    const text = drop === undefined ? this.text(name) : this.text(name).replace(drop, "");
    if (!new RegExp(`^[0-9]{${count}}$`, "u").test(text)) {
      throw mismatch(this.fn);
    }
    return text;
  }

  texts(name: string): string[] {
    return arrayOf(this.fn, this.fields[name]).map((text) => textOf(this.fn, text));
  }

  array(name: string): unknown[] {
    return arrayOf(this.fn, this.fields[name]);
  }

  /**
   * A JSON number in its short decimal form, with no exponent: `13.75`, and `13` for `13.0`. Anything else is
   * `upstream`.
   */
  decimal(name: string): string {
    const text = numberText(this.fields[name]);
    if (text === undefined || !DECIMAL.test(text)) {
      throw mismatch(this.fn);
    }
    return text.includes(".") ? shortDecimal(text) : text;
  }

  /** A whole number, or null when the reply sends null. */
  optInt(name: string): number | null {
    const value = this.fields[name];
    return value === null ? null : intOf(this.fn, value);
  }

  /** The `id`, as text. The API writes it as a number or as text. */
  id(): string {
    const { id } = this.fields;
    return textOf(this.fn, Number.isSafeInteger(id) ? String(id) : id);
  }
}

export function textOf(fn: string, value: unknown): string {
  if (typeof value !== "string") {
    throw mismatch(fn);
  }
  return value;
}

function intOf(fn: string, value: unknown): number {
  if (!Number.isSafeInteger(value)) {
    throw mismatch(fn);
  }
  return value as number;
}

export function arrayOf(fn: string, value: unknown): unknown[] {
  if (!Array.isArray(value)) {
    throw mismatch(fn);
  }
  return value;
}

/** Each item of a list reply, read by `read`. A body that is not a list is `upstream`. */
export function listOf<T>(fn: string, body: unknown, read: (raw: Item) => T): T[] {
  return arrayOf(fn, body).map((item) => read(new Item(fn, item)));
}

/** Text order (C-NULL-2): code units, which is the order of ASCII keys and of the codes we sort. */
export function by<T>(key: (item: T) => string): (a: T, b: T) => number {
  return (a, b) => {
    const [x, y] = [key(a), key(b)];
    if (x === y) {
      return 0;
    }
    return x < y ? -1 : 1;
  };
}
