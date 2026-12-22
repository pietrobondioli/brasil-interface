import { DIGITS, mask, randomChars } from "../digits.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { flagOf, rejectUndeclared } from "../options.js";

/** Options for {@link generate}. */
export interface GenerateOptions {
  /** Return `00000-000` instead of 8 digits. Default `false`. */
  formatted?: boolean;
}

const SHAPE: Shape = {
  separators: " .-",
  upper: false,
  pattern: /^[0-9]{8}$/u,
  rule: "cep.R1",
  steps: { symbol: "cep.R2", alphabet: "cep.R3", length: "cep.R1", chars: /[0-9]/u, size: 8 },
};
const MASK = "ddddd-ddd";

/**
 * Tells whether the value has the shape of a CEP: 8 digits after normalisation. Does not check that
 * the CEP exists. Never throws because of the value; a non-string value gives `false`.
 */
export function isValid(value: string): boolean {
  return canonical(value, SHAPE) !== undefined;
}

/**
 * Formats as `00000-000`. Throws {@link BrasilInterfaceError} (`invalid_input`) for a value of the
 * wrong shape.
 */
export function format(value: string): string {
  return mask(MASK, canonicalOrThrow("cep.format", value, SHAPE));
}

/**
 * Generates an 8-digit CEP. **Test data only**: a generated CEP can be one in use.
 */
export function generate(options?: GenerateOptions): string {
  rejectUndeclared("cep.generate", ["formatted"], options);
  const formatted = flagOf("cep.generate", "formatted", options?.formatted, "cep.R7");
  const s = randomChars(8, DIGITS);
  return formatted ? mask(MASK, s) : s;
}
