import { stateRegions } from "../generated/data.js";
import { stateStates as rows } from "../generated/stateStates.js";
import { badArgument, BrasilInterfaceError } from "../errors.js";
import { canonical, foldedName, type Shape } from "../normalise.js";
import { ufOf } from "../uf.js";

/** A federative unit, as the lookups and {@link list} return it (state.R1 to state.R3). */
export interface StateInfo {
  /** The 2-digit IBGE code. */
  readonly ibgeCode: string;
  /** The 2-letter abbreviation (sigla). */
  readonly uf: string;
  /** The name, with accents. */
  readonly name: string;
  /** The region code: `N`, `NE`, `SE`, `S` or `CO`. */
  readonly region: string;
}

/** A region, as {@link getRegions} returns it (state.R3). */
export interface RegionInfo {
  /** The region code, e.g. `N`. */
  readonly code: string;
  /** The region name, e.g. `Norte`. */
  readonly name: string;
}

type Row = (typeof rows)[number];

const CODE: Shape = { separators: "", upper: false, pattern: /^[0-9]{2}$/u, rule: "state.R4" };
const REGION: Shape = { separators: "", upper: true, pattern: /^[A-Z]{1,2}$/u, rule: "state.R6" };

function toInfo([ibgeCode, uf, name, region]: Row): StateInfo {
  return { ibgeCode, uf, name, region };
}

/** The state with this 2-digit IBGE code, or `null`. A key that is not 2 digits gives `null` (C-NULL-1). */
export function getByIbgeCode(code: string): StateInfo | null {
  const s = canonical(code, CODE);
  const row = rows.find((r) => r[0] === s);
  return row === undefined ? null : toInfo(row);
}

/** The name of the state with this 2-digit IBGE code, or `null` (C-NULL-1). */
export function getNameByCode(code: string): string | null {
  return getByIbgeCode(code)?.name ?? null;
}

/**
 * The 2-digit IBGE code of the state with this name. Accents and case are ignored and spaces are
 * collapsed (C-NORM-10, state.R7). There is no partial match. Returns `null` if nothing matches.
 */
export function getCodeByName(name: string): string | null {
  const key = foldedName(name);
  const row = rows.find((r) => foldedName(r[2]) === key);
  return row === undefined ? null : row[0];
}

/**
 * The UTC offset of the state as `-HH:MM` (state.R8 to state.R10). Throws {@link BrasilInterfaceError}
 * (`invalid_argument`) for a UF that is not one of the 27, and `unsupported` for AM (state.R11).
 */
export function getTimezone(uf: string): string {
  const state = ufOf("state.getTimezone", uf, "state.R5");
  const timezone = rows.find((r) => r[1] === state)?.[4];
  if (timezone === undefined || timezone === null) {
    throw new BrasilInterfaceError(
      "unsupported",
      "state.getTimezone",
      "state.getTimezone: AM has two time zones and no municipality table (DEC-118)",
      { rule: "state.R11" },
    );
  }
  return timezone;
}

/**
 * The capital municipality of the UF, e.g. `SP` gives `São Paulo` (state.R13). Throws
 * {@link BrasilInterfaceError} (`invalid_argument`) for a UF that is not one of the 27 (state.R5).
 */
export function getCapital(uf: string): string {
  const state = ufOf("state.getCapital", uf, "state.R5");
  const row = rows.find((r) => r[1] === state) as Row;
  return row[5];
}

/** The 27 states and the Federal District, in ascending IBGE code order (C-NULL-2). */
export function list(): readonly StateInfo[] {
  return rows.map(toInfo);
}

/**
 * The states of one region, in ascending IBGE code order. The region is trimmed and case-folded (C-NORM-5).
 * Throws {@link BrasilInterfaceError} (`invalid_argument`) for a region that is not N, NE, SE, S or CO.
 */
export function listByRegion(region: string): readonly StateInfo[] {
  const code = canonical(region, REGION);
  if (code === undefined || !Object.hasOwn(stateRegions, code)) {
    throw badArgument(
      "state.listByRegion",
      "region",
      "state.R6",
      "region must be N, NE, SE, S or CO",
    );
  }
  return rows.filter((r) => r[3] === code).map(toInfo);
}

/** The five regions, in ascending code order (C-NULL-2). */
export function getRegions(): readonly RegionInfo[] {
  return Object.entries(stateRegions).map(([code, name]) => ({ code, name }));
}
