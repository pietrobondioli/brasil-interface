import { bankBanks as rows } from "../generated/bankBanks.js";
import { canonical, type Shape } from "../normalise.js";

/** One participant of the STR, as the lookups and {@link list} return it (bank.R8). */
export interface BankInfo {
  /** The 8-digit ISPB. */
  readonly ispb: string;
  /** The short name (`Nome_Reduzido`). */
  readonly shortName: string;
  /** The 3-digit clearing code, or `null` when the participant has none (DEC-110). */
  readonly code: string | null;
  /** Whether the participant takes part in the clearing house (`Sim`). */
  readonly participatesInCompe: boolean;
  /** The main access, `RSFN` or `Internet`. */
  readonly mainAccess: string;
  /** The full name (`Nome_Extenso`). */
  readonly fullName: string;
  /** The start of operation, an ISO date `YYYY-MM-DD`. */
  readonly startDate: string;
}

const CODE: Shape = { separators: " ", upper: false, pattern: /^[0-9]{3}$/u, rule: "bank.R2" };
const ISPB: Shape = { separators: " ", upper: false, pattern: /^[0-9]{8}$/u, rule: "bank.R2" };

type Row = (typeof rows)[number];

function toInfo([ispb, shortName, code, compe, mainAccess, fullName, startDate]: Row): BankInfo {
  return {
    ispb,
    shortName,
    code,
    participatesInCompe: compe === "Sim",
    mainAccess,
    fullName,
    startDate,
  };
}

/** The participant with this 3-digit clearing code, or `null`. A key that is not 3 digits gives `null` (C-NULL-1). */
export function getByCode(code: string): BankInfo | null {
  const s = canonical(code, CODE);
  const row = rows.find((r) => r[2] === s);
  return row === undefined ? null : toInfo(row);
}

/** The participant with this 8-digit ISPB, or `null`. A key that is not 8 digits gives `null` (C-NULL-1). */
export function getByIspb(ispb: string): BankInfo | null {
  const s = canonical(ispb, ISPB);
  const row = rows.find((r) => r[0] === s);
  return row === undefined ? null : toInfo(row);
}

/** All 474 participants, in ascending ISPB order (bank.R7). */
export function list(): readonly BankInfo[] {
  return rows.map(toInfo);
}
