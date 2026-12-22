import { BrasilInterfaceApiError } from "./errors.js";

/** The error for a reply body outside the shape the rules give (C-ERR-2, `upstream`). */
export function mismatch(fn: string): BrasilInterfaceApiError {
  return new BrasilInterfaceApiError("upstream", fn, `${fn}: the reply has an unknown shape`, {
    rule: "C-ERR-2",
  });
}

/** A JSON number in short decimal form: no exponent (brasilApi.R18). */
const DECIMAL = /^-?[0-9]+(?:\.[0-9]+)?$/u;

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

  texts(name: string): string[] {
    return arrayOf(this.fn, this.fields[name]).map((text) => textOf(this.fn, text));
  }

  array(name: string): unknown[] {
    return arrayOf(this.fn, this.fields[name]);
  }

  /** A JSON number in its short decimal form, with no exponent: `13.75`. Anything else is `upstream`. */
  decimal(name: string): string {
    const value = this.fields[name];
    const text = typeof value === "number" ? String(value) : "";
    if (!DECIMAL.test(text)) {
      throw mismatch(this.fn);
    }
    return text;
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
  return (a, b) => (key(a) < key(b) ? -1 : 1);
}
