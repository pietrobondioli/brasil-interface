import { cepCepRanges as ranges } from "../generated/cepCepRanges.js";
import { DIGITS, mask, randomChars } from "../digits.js";
import { BrasilInterfaceError } from "../errors.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { flagOf, rejectUndeclared } from "../options.js";

/** The UF of a CEP, as {@link getState} returns it (cep.R19). */
export interface CepState {
  /** The 2-letter abbreviation (sigla). */
  readonly uf: string;
}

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

/** The canonical form of a CEP: 8 digits, no mask. Throws {@link BrasilInterfaceError} (`invalid_input`) for a wrong shape. */
export function parse(value: string): string {
  return canonicalOrThrow("cep.parse", value, SHAPE);
}

/**
 * The UF that owns the CEP's range (cep.R19). Throws `invalid_input` for a wrong shape (cep.R18), `out_of_range`
 * for `00000000` to `00999999` (cep.R21), and `unsupported` for a CEP in a range with no UF (cep.R20).
 */
export function getState(value: string): CepState {
  const s = canonicalOrThrow("cep.getState", value, SHAPE);
  if (s < "01000000") {
    throw new BrasilInterfaceError(
      "out_of_range",
      "cep.getState",
      "cep.getState: 00000000 to 00999999 is out of range",
      {
        rule: "cep.R21",
      },
    );
  }
  // The table covers 01000000 to 99999999 with no gap (cep.R22), so one row always matches.
  const [, , uf] = ranges.find(([start, end]) => start <= s && s <= end) as (typeof ranges)[number];
  if (uf === "") {
    throw new BrasilInterfaceError(
      "unsupported",
      "cep.getState",
      "cep.getState: no UF for this CEP range",
      {
        rule: "cep.R20",
      },
    );
  }
  return { uf };
}
