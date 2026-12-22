import { DIGITS, mask, randomChars, randomIndex, valueAt, weightedSum } from "../digits.js";
import { BrasilInterfaceError, badArgument } from "../errors.js";
import { canonical, canonicalOrThrow, type Shape, trim } from "../normalise.js";
import { flagOf, rejectUndeclared } from "../options.js";

/** Options for {@link isValid}. */
export interface IsValidOptions {
  /** Check the check digit of SP, RJ and MG. Other UFs have none: `false` checks their shape only. Default `true`. */
  checkDigit?: boolean;
}

/** Options for {@link generate}. */
export interface GenerateOptions {
  /** `SP`, `RJ` or `MG`. Default: one of them, at random. */
  uf?: string;
  /** Return the mask of the UF: SP `dd.ddd.ddd-d`, RJ `d.ddd.ddd-d`. MG has no mask. Default `false`. */
  formatted?: boolean;
}

const UFS = new Set(
  "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split(" "),
);
// The UFs with a check digit rule (R3, R5, R7). The only ones generate() makes.
const CHECKED = ["SP", "RJ", "MG"];

const SEPARATORS = ".- ";
const SP: Shape = {
  separators: SEPARATORS,
  upper: true,
  pattern: /^[0-9]{8}[0-9X]$/u,
  rule: "rg.R2",
};
const RJ: Shape = { separators: SEPARATORS, upper: true, pattern: /^[0-9]{8}$/u, rule: "rg.R4" };
const MG: Shape = { separators: SEPARATORS, upper: true, pattern: /^M?[0-9]{8}$/u, rule: "rg.R6" };
const OTHER: Shape = {
  separators: SEPARATORS,
  upper: true,
  pattern: /^[A-Z0-9]+$/u,
  rule: "rg.R8",
};
const SHAPES = new Map<string, Shape>([
  ["SP", SP],
  ["RJ", RJ],
  ["MG", MG],
]);
const MASKS = new Map([
  ["SP", "dd.ddd.ddd-d"],
  ["RJ", "d.ddd.ddd-d"],
]);
const SP_WEIGHTS = [2, 3, 4, 5, 6, 7, 8, 9];
const RJ_WEIGHTS = [2, 1, 2, 1, 2, 1, 2];
const MG_PREFIX = /^M?/u;

/** The UF trimmed and folded to upper case, or `invalid_argument` (rg.R1). */
function ufOf(fn: string, value: unknown): string {
  const uf =
    typeof value === "string" ? trim(value).replace(/[a-z]/gu, (c) => c.toUpperCase()) : "";
  if (!UFS.has(uf)) {
    throw badArgument(fn, "uf", "rg.R1", "uf is not one of the 27 codes");
  }
  return uf;
}

/** The check character of SP's eight digits (R3): 11 minus the sum mod 11, with 11 giving `0` and 10 giving `X`. */
function spCheck(d: string): string {
  const c = (11 - (weightedSum(d, SP_WEIGHTS) % 11)) % 11;
  return c === 10 ? "X" : String(c);
}

/** The check digit of RJ's seven digits (R5, and MG's R7): a product of 10 or more counts its two digits. */
function rjCheck(d: string): string {
  const s = RJ_WEIGHTS.reduce((sum, w, i) => {
    const p = valueAt(d, i) * w;
    return sum + (p < 10 ? p : Math.floor(p / 10) + (p % 10));
  }, 0);
  return String((10 - (s % 10)) % 10);
}

/** The shape of the UF's value; other UFs take letters and digits only (R8). */
function shapeOf(uf: string): Shape {
  return SHAPES.get(uf) ?? OTHER;
}

/** The canonical form: MG always carries its `M`. */
function withM(uf: string, s: string): string {
  return uf === "MG" ? s.replace(MG_PREFIX, "M") : s;
}

/** The check character a canonical value must end with, for a UF that has one. */
function expectedCheck(uf: string, c: string): string {
  return uf === "SP" ? spCheck(c.slice(0, 8)) : rjCheck(c.slice(-8, -1));
}

/** The value's canonical form, or `invalid_input` with the UF's shape rule. */
function parseOrThrow(fn: string, uf: string, value: unknown): string {
  return withM(uf, canonicalOrThrow(fn, value, shapeOf(uf)));
}

/** The value with the UF's mask. MG and the other UFs have none. */
function masked(uf: string, s: string): string {
  const pattern = MASKS.get(uf);
  return pattern === undefined ? s : mask(pattern, s);
}

/**
 * Tells whether the value is an RG of the UF. Checks the check digit of SP, RJ and MG unless
 * `checkDigit` is false; other UFs have no check digit, so `checkDigit` true is `unsupported` for them.
 * Never throws because of the value; a non-string value gives `false`.
 */
export function isValid(value: string, uf: string, options?: IsValidOptions): boolean {
  rejectUndeclared("rg.isValid", ["checkDigit"], options);
  const checkDigit =
    options?.checkDigit === undefined
      ? true
      : flagOf("rg.isValid", "checkDigit", options.checkDigit, "rg.R9");
  const code = ufOf("rg.isValid", uf);
  if (checkDigit && !CHECKED.includes(code)) {
    throw new BrasilInterfaceError(
      "unsupported",
      "rg.isValid",
      `rg.isValid: ${code} has no check digit rule`,
      {
        rule: "rg.R9",
      },
    );
  }
  const s = canonical(value, shapeOf(code));
  if (s === undefined) {
    return false;
  }
  const c = withM(code, s);
  return !checkDigit || c.slice(-1) === expectedCheck(code, c);
}

/**
 * Formats the RG of the UF: SP `dd.ddd.ddd-d`, RJ `d.ddd.ddd-d`, MG and other UFs unmasked. Throws
 * {@link BrasilInterfaceError}: `invalid_argument` for a UF that is not one of the 27, `invalid_input`
 * for a value of the wrong shape. Does not check the check digit.
 */
export function format(value: string, uf: string): string {
  const code = ufOf("rg.format", uf);
  return masked(code, parseOrThrow("rg.format", code, value));
}

/**
 * Returns the canonical form of the RG of the UF. Throws {@link BrasilInterfaceError}:
 * `invalid_argument` for a UF that is not one of the 27, `invalid_input` for a value of the wrong
 * shape. Does not check the check digit.
 */
export function parse(value: string, uf: string): string {
  return parseOrThrow("rg.parse", ufOf("rg.parse", uf), value);
}

/** A random value of SP, RJ or MG, canonical, with its check digit. */
function make(uf: string): string {
  if (uf === "SP") {
    const d = randomChars(8, DIGITS);
    return d + spCheck(d);
  }
  const d = randomChars(7, DIGITS);
  return withM(uf, d + rjCheck(d));
}

/** The UF of the generate option, which must be SP, RJ or MG. */
function generatedUf(uf: unknown): string {
  const code = ufOf("rg.generate", uf);
  if (!CHECKED.includes(code)) {
    throw new BrasilInterfaceError(
      "unsupported",
      "rg.generate",
      `rg.generate: ${code} is not generated`,
      {
        rule: "rg.R10",
      },
    );
  }
  return code;
}

/**
 * Generates an RG of SP, RJ or MG, valid with its check digit. **Test data only**: a generated RG can
 * belong to a real person.
 */
export function generate(options?: GenerateOptions): string {
  rejectUndeclared("rg.generate", ["uf", "formatted"], options);
  const formatted = flagOf("rg.generate", "formatted", options?.formatted, "rg.R10");
  const [pick = "SP"] = CHECKED.slice(randomIndex(CHECKED.length));
  const uf = options?.uf === undefined ? pick : generatedUf(options.uf);
  const s = make(uf);
  return formatted ? masked(uf, s) : s;
}
