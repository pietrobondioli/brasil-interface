import { areaCodeAreaCodes as rows } from "../generated/areaCodeAreaCodes.js";
import { BrasilInterfaceError } from "../errors.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";
import { ufOf } from "../uf.js";

/** A DDD and the UFs it covers, as {@link getInfo} returns it (areaCode.R4). */
export interface AreaCodeInfo {
  /** The 2-digit DDD. */
  readonly ddd: string;
  /** The UFs, sorted, with no repeats: one or two. */
  readonly states: readonly string[];
}

const CODE: Shape = { separators: " ", upper: false, pattern: /^[0-9]{7}$/u, rule: "areaCode.R3" };
const DDD: Shape = { separators: " ", upper: false, pattern: /^[0-9]{2}$/u, rule: "areaCode.R4" };

/**
 * The DDD of the municipality with this 7-digit IBGE code, or `null` if the code is absent, malformed or not
 * a current municipality. Never throws (C-NULL-1).
 */
export function getByMunicipalityCode(code: string): string | null {
  const s = canonical(code, CODE);
  const row = rows.find(([known]) => known === s);
  return row === undefined ? null : row[1];
}

/**
 * The DDD with its UFs. Throws {@link BrasilInterfaceError} (`invalid_input`, areaCode.R1) for a value that is not one of the 67 DDDs.
 */
export function getInfo(ddd: string): AreaCodeInfo {
  const s = canonicalOrThrow("areaCode.getInfo", ddd, DDD);
  const states = [...new Set(rows.filter(([, known]) => known === s).map(([, , uf]) => uf))].sort(
    (a, b) => (a < b ? -1 : Number(a > b)),
  );
  if (states.length === 0) {
    throw new BrasilInterfaceError(
      "invalid_input",
      "areaCode.getInfo",
      "areaCode.getInfo: not one of the 67 DDDs",
      {
        rule: "areaCode.R1",
      },
    );
  }
  return { ddd: s, states };
}

/**
 * The DDDs with a current municipality in the UF, sorted. Throws {@link BrasilInterfaceError} (`invalid_argument`)
 * for an unknown UF.
 */
export function listByState(uf: string): string[] {
  const state = ufOf("areaCode.listByState", uf);
  return [...new Set(rows.filter(([, , known]) => known === state).map(([, ddd]) => ddd))].sort(
    (a, b) => (a < b ? -1 : Number(a > b)),
  );
}
