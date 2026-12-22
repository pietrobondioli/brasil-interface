import { municipalityMunicipalities as rows } from "../generated/municipalityMunicipalities.js";
import { bounded, canonical, collapse, type Shape } from "../normalise.js";
import { ufOf } from "../uf.js";
import { rejectExtra } from "../options.js";

/** A municipality, as {@link getByCode} returns it. */
export interface MunicipalityInfo {
  /** The 7-digit IBGE code. */
  readonly code: string;
  readonly name: string;
  readonly uf: string;
}

const CODE: Shape = { separators: "", upper: false, pattern: /^[0-9]{7}$/u };

/** The accented letters that fold, by base letter (C-NORM-10). */
const ACCENTS = { a: "áàâãäÁÀÂÃÄ", c: "çÇ", e: "éêÉÊ", i: "íÍ", o: "óôõÓÔÕ", u: "úüÚÜ" };
const BASE = new Map(
  Object.entries(ACCENTS).flatMap(([base, letters]) => [...letters].map((c) => [c, base] as const)),
);

/** The form two names are compared in: one space between words, no accents, ASCII lower case (R3). */
function fold(name: string): string {
  return [...collapse(name).replace(/[A-Z]/gu, (c) => c.toLowerCase())]
    .map((c) => BASE.get(c) ?? c)
    .join("");
}

/**
 * The municipality with this 7-digit IBGE code, or `null` if the code is absent or malformed.
 */
export function getByCode(code: string): MunicipalityInfo | null;
export function getByCode(code: string, extra?: unknown): MunicipalityInfo | null {
  rejectExtra("municipality.getByCode", extra);
  const s = canonical(code, CODE);
  const row = rows.find(([known]) => known === s);
  return row === undefined ? null : { code: row[0], name: row[1], uf: row[2] };
}

/**
 * The 7-digit IBGE code of a municipality, looked up by name inside a UF. Accents and case are folded (C-NORM-10).
 * Returns `null` if nothing matches. Throws {@link BrasilInterfaceError} (`invalid_argument`) for an unknown UF.
 */
export function getCodeByName(name: string, uf: string): string | null;
export function getCodeByName(name: string, uf: string, extra?: unknown): string | null {
  rejectExtra("municipality.getCodeByName", extra);
  const state = ufOf("municipality.getCodeByName", uf);
  const wanted = bounded(name);
  if (wanted === undefined || wanted === "") {
    return null;
  }
  const key = fold(wanted);
  const row = rows.find(([, known, rowUf]) => rowUf === state && fold(known) === key);
  return row === undefined ? null : row[0];
}
