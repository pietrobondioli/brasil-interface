import { badArgument } from "../errors.js";
import { DIGITS, mask, randomChars, valueAt } from "../digits.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { flagOf, rejectUndeclared } from "../options.js";

/** Options for {@link generate}. */
export interface GenerateOptions {
  /** Return the display mask (`ABC-1234` for the old format). Default `false`. */
  formatted?: boolean;
  /** `"mercosul"` (`ABC1D23`) or `"legacy"` (`ABC1234`). Default `"mercosul"`. */
  plateFormat?: "mercosul" | "legacy";
}

/** What {@link getFormat} returns for a valid plate. */
export interface LicensePlateFormat {
  /** `"mercosul"` for `LLLNLNN`, `"legacy"` for `LLLNNNN`. */
  format: "mercosul" | "legacy";
}

const SHAPE: Shape = {
  separators: "- ",
  upper: true,
  pattern: /^(?:[A-Z]{3}[0-9][A-Z][0-9]{2}|[A-Z]{3}[0-9]{4})$/u,
  rule: "licensePlate.R4",
  steps: {
    symbol: "licensePlate.R2",
    alphabet: "licensePlate.R3",
    length: "licensePlate.R1",
    chars: /[A-Z0-9]/u,
    size: 7,
  },
};
const LEGACY = /^[A-Z]{3}[0-9]{4}$/u;
const LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";

/**
 * Tells whether the value is a plate in either format, after normalisation: `ABC1D23` (Mercosul) or
 * `ABC1234` (old). Plates have no check digit. Never throws because of the value; a non-string value
 * gives `false`.
 */
export function isValid(value: string): boolean {
  return canonical(value, SHAPE) !== undefined;
}

/**
 * Formats as `ABC1D23` (Mercosul) or `ABC-1234` (old). Throws {@link BrasilInterfaceError}
 * (`invalid_input`) for a value of neither format.
 */
export function format(value: string): string {
  const s = canonicalOrThrow("licensePlate.format", value, SHAPE);
  return LEGACY.test(s) ? mask("ddd-dddd", s) : s;
}

/**
 * Tells which format a valid plate is in. Throws {@link BrasilInterfaceError} (`invalid_input`) for
 * a value of neither format.
 */
export function getFormat(value: string): LicensePlateFormat {
  const s = canonicalOrThrow("licensePlate.getFormat", value, SHAPE);
  return { format: LEGACY.test(s) ? "legacy" : "mercosul" };
}

/**
 * Returns the canonical form (7 characters, uppercase, no separator) of a plate valid under R6. Any
 * other value throws {@link BrasilInterfaceError} (`invalid_input`). No mask is added (R14).
 */
export function parse(value: string): string {
  return canonicalOrThrow("licensePlate.parse", value, SHAPE);
}

/**
 * Converts an old-format plate to Mercosul: the 5th character, a digit, becomes the letter at its
 * index (`0` gives `A`, `9` gives `J`). A Mercosul plate comes back unchanged. Throws
 * {@link BrasilInterfaceError} (`invalid_input`) for a value of neither format.
 */
export function convertToMercosul(value: string): string {
  const s = canonicalOrThrow("licensePlate.convertToMercosul", value, SHAPE);
  if (!LEGACY.test(s)) {
    return s;
  }
  return `${s.slice(0, 4)}${LETTERS.charAt(valueAt(s, 4))}${s.slice(5)}`;
}

/**
 * Generates a plate in the chosen format. **Test data only**: a generated plate can belong to a real
 * vehicle.
 */
export function generate(options?: GenerateOptions): string {
  rejectUndeclared("licensePlate.generate", ["formatted", "plateFormat"], options);
  const formatted = flagOf(
    "licensePlate.generate",
    "formatted",
    options?.formatted,
    "licensePlate.R8",
  );
  const plateFormat: unknown =
    options?.plateFormat === undefined ? "mercosul" : options.plateFormat;
  if (plateFormat !== "mercosul" && plateFormat !== "legacy") {
    throw badArgument(
      "licensePlate.generate",
      "plateFormat",
      "licensePlate.R13",
      "plateFormat must be mercosul or legacy",
    );
  }
  const s =
    plateFormat === "legacy"
      ? `${randomChars(3, LETTERS)}${randomChars(4, DIGITS)}`
      : `${randomChars(3, LETTERS)}${randomChars(1, DIGITS)}${randomChars(1, LETTERS)}${randomChars(2, DIGITS)}`;
  return formatted ? format(s) : s;
}
