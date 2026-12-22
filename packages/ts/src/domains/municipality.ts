import { municipalityMunicipalities as rows } from "../generated/municipalityMunicipalities.js";
import { canonical, foldedName, type Shape } from "../normalise.js";
import { ufOf } from "../uf.js";

/** A municipality, as {@link getByCode} returns it. */
export interface MunicipalityInfo {
  /** The 7-digit IBGE code. */
  readonly code: string;
  readonly name: string;
  readonly uf: string;
}

const CODE: Shape = {
  separators: "",
  upper: false,
  pattern: /^[0-9]{7}$/u,
  rule: "municipality.R1",
};

/**
 * The municipality with this 7-digit IBGE code, or `null` if the code is absent or malformed.
 */
export function getByCode(code: string): MunicipalityInfo | null {
  const s = canonical(code, CODE);
  const row = rows.find(([known]) => known === s);
  return row === undefined ? null : { code: row[0], name: row[1], uf: row[2] };
}

/**
 * The 7-digit IBGE code of a municipality, looked up by name inside a UF. Accents and case are folded (C-NORM-10).
 * Returns `null` if nothing matches. Throws {@link BrasilInterfaceError} (`invalid_argument`) for an unknown UF.
 */
export function getCodeByName(name: string, uf: string): string | null {
  const state = ufOf("municipality.getCodeByName", uf);
  const key = foldedName(name);
  const row = rows.find(([, known, rowUf]) => rowUf === state && foldedName(known) === key);
  return row === undefined ? null : row[0];
}
