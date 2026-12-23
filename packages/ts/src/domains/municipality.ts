import { municipalityAreaCodes as areaRows } from "../generated/municipalityAreaCodes.js";
import { municipalityMunicipalities as rows } from "../generated/municipalityMunicipalities.js";
import { BrasilInterfaceError } from "../errors.js";
import { canonical, canonicalOrThrow, foldedName, type Shape } from "../normalise.js";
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
const DDD: Shape = {
  separators: "",
  upper: false,
  pattern: /^[0-9]{2}$/u,
  rule: "municipality.R11",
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

/** Every municipality, in code order (municipality.R10). */
export function list(): readonly MunicipalityInfo[] {
  return rows.map(([code, name, uf]) => ({ code, name, uf }));
}

/**
 * The current municipalities of one DDD, in code order (municipality.R11). Throws {@link BrasilInterfaceError}
 * (`invalid_input`) for a value that is not one of the 67 DDDs.
 */
export function listByAreaCode(ddd: string): readonly MunicipalityInfo[] {
  const s = canonicalOrThrow("municipality.listByAreaCode", ddd, DDD);
  const codes = new Set(areaRows.filter(([, known]) => known === s).map(([code]) => code));
  if (codes.size === 0) {
    throw new BrasilInterfaceError(
      "invalid_input",
      "municipality.listByAreaCode",
      "municipality.listByAreaCode: not one of the 67 DDDs",
      {
        rule: "municipality.R11",
      },
    );
  }
  return list().filter(({ code }) => codes.has(code));
}
