import { BrasilInterfaceError } from "../errors.js";
import { allSame, DIGITS, mask, mod11, randomChars, valueAt, weightedSum } from "../digits.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { flagOf } from "../options.js";

export interface FormatOptions {
  obfuscate?: boolean;
}

export interface GenerateOptions {
  formatted?: boolean;
}

export interface CpfInfo {
  fiscalRegion: string;
  states: string[];
}

const SHAPE: Shape = { separators: " .-", upper: false, pattern: /^[0-9]{11}$/ };
const MASK = "ddd.ddd.ddd-dd";
const W1 = [10, 9, 8, 7, 6, 5, 4, 3, 2];
const W2 = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2];

// Fiscal region (position 9) to UFs, cpf.R6. Regions 5-8 are unconfirmed in the source.
const REGIONS: Readonly<Record<string, readonly string[]>> = {
  "0": ["RS"],
  "1": ["DF", "GO", "MS", "MT", "TO"],
  "2": ["AC", "AM", "AP", "PA", "RO", "RR"],
  "3": ["CE", "MA", "PI"],
  "4": ["AL", "PB", "PE", "RN"],
  "5": ["BA", "SE"],
  "6": ["MG"],
  "7": ["ES", "RJ"],
  "8": ["SP"],
  "9": ["PR", "SC"],
};

/** Both check digits match (R3, R4). Does not check the all-same rule. */
function checkDigitsOk(s: string): boolean {
  const dv1 = mod11(weightedSum(s.slice(0, 9), W1));
  const dv2 = mod11(weightedSum(s.slice(0, 10), W2));
  return dv1 === valueAt(s, 9) && dv2 === valueAt(s, 10);
}

function valid(s: string): boolean {
  return !allSame(s) && checkDigitsOk(s);
}

function build(): string {
  const base = randomChars(9, DIGITS);
  const dv1 = mod11(weightedSum(base, W1));
  return `${base}${dv1}${mod11(weightedSum(`${base}${dv1}`, W2))}`;
}

export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && valid(s);
}

export function format(value: string, options?: FormatOptions): string {
  const obfuscate = flagOf("cpf.format", options?.obfuscate);
  const s = canonicalOrThrow("cpf.format", value, SHAPE);
  return mask(MASK, obfuscate ? `***${s.slice(3, 9)}**` : s);
}

export function parse(value: string): string {
  return canonicalOrThrow("cpf.parse", value, SHAPE);
}

export function generate(options?: GenerateOptions): string {
  const formatted = flagOf("cpf.generate", options?.formatted);
  let s = build();
  while (!valid(s)) s = build();
  return formatted ? mask(MASK, s) : s;
}

export function getInfo(value: string): CpfInfo {
  const s = canonicalOrThrow("cpf.getInfo", value, SHAPE);
  if (!valid(s)) {
    throw new BrasilInterfaceError(
      "invalid_check_digit",
      "cpf.getInfo",
      "cpf.getInfo: check digits do not match",
    );
  }
  const region = s.charAt(8);
  return { fiscalRegion: region, states: [...(REGIONS[region] ?? [])] };
}
