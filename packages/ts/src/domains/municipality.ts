import { BrasilInterfaceError } from "../errors.js";
import { municipalityMunicipalities as rows } from "../generated/municipalityMunicipalities.js";
import { bounded, canonical, collapse, type Shape } from "../normalise.js";
import { ufOf } from "../uf.js";

export interface Municipality {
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

export function getByCode(code: string): Municipality | null {
  const s = canonical(code, CODE);
  const row = rows.find(([known]) => known === s);
  return row === undefined ? null : { code: row[0], name: row[1], uf: row[2] };
}

export function getCodeByName(name: string, uf: string): string | null {
  const fn = "municipality.getCodeByName";
  const state = ufOf(fn, uf);
  const wanted = bounded(name);
  if (wanted === undefined || wanted === "") {
    throw new BrasilInterfaceError(
      "invalid_input",
      fn,
      `${fn}: name is empty, too long or not text`,
    );
  }
  const key = fold(wanted);
  const row = rows.find(([, known, rowUf]) => rowUf === state && fold(known) === key);
  return row === undefined ? null : row[0];
}
