import { mask, randomIndex } from "../digits.js";
import { legalNatureLegalNature as rows } from "../generated/legalNatureLegalNature.js";
import { badArgument } from "../errors.js";
import { canonical, canonicalOrThrow, trimmed, type Shape } from "../normalise.js";

/** A legal nature code, as {@link get} and {@link list} return it (legalNature.R9, R10). */
export interface LegalNatureInfo {
  /** The 4-digit canonical code, e.g. `2062`. */
  readonly code: string;
  /** The name as the TNJ 2021 prints it. */
  readonly description: string;
  /** The first digit: `1` to `5` (R10). */
  readonly category: string;
}

type Row = (typeof rows)[number];

// C-NORM-3: the hyphen and the space are removed. Four ASCII digits remain (R8). Every failure of the shape,
// a value over the cap or not text included, reports R8 (DEC-223, DEC-225).
const CATEGORY = /^[1-5]$/u;

const SHAPE: Shape = {
  separators: "- ",
  upper: false,
  pattern: /^[0-9]{4}$/u,
  rule: "legalNature.R8",
};

function toInfo([code, description, category]: Row): LegalNatureInfo {
  return { code, description, category };
}

/** Whether the value is one of the 92 codes of the table, after R6 and R8 (R3, R9). Never throws. */
export function isValid(value: string): boolean {
  const s = canonical(value, SHAPE);
  return s !== undefined && rows.some((r) => r[0] === s);
}

/** The record of a code, or `null` when the value is not one of the 92 codes (R4, C-NULL-1). Never throws. */
export function get(value: string): LegalNatureInfo | null {
  const s = canonical(value, SHAPE);
  const row = s === undefined ? undefined : rows.find((r) => r[0] === s);
  return row === undefined ? null : toInfo(row);
}

/** The name of a code, or `null` when the value is not one of the 92 codes (R4, C-NULL-1). Never throws. */
export function getDescription(value: string): string | null {
  return get(value)?.description ?? null;
}

/** Formats the code as `NNN-D` (R12). Shape only: it does not check the table (C-SIG-2). Throws {@link BrasilInterfaceError} (`invalid_input`). */
export function format(value: string): string {
  return mask("ddd-d", canonicalOrThrow("legalNature.format", value, SHAPE));
}

/** Returns the 4-digit canonical form (R12). Shape only: it does not check the table (C-SIG-2). Throws {@link BrasilInterfaceError} (`invalid_input`). */
export function parse(value: string): string {
  return canonicalOrThrow("legalNature.parse", value, SHAPE);
}

/** A code of the table, in the canonical form (R13). Test data only: never use it as a real code. */
export function generate(): string {
  return (rows[randomIndex(rows.length)] as Row)[0];
}

/** The 92 codes, in ascending code order (R5, R14). */
export function list(): readonly LegalNatureInfo[] {
  return rows.map(toInfo);
}

/**
 * The codes of one category, the first digit, in ascending code order (R10, R14). The category is trimmed (R6).
 * Throws {@link BrasilInterfaceError} (`invalid_argument`, field `category`) for anything that is not `1` to `5`.
 */
export function listByCategory(category: string): readonly LegalNatureInfo[] {
  const digit = trimmed(category);
  if (digit === undefined || !CATEGORY.test(digit)) {
    throw badArgument(
      "legalNature.listByCategory",
      "category",
      "legalNature.R10",
      "category must be 1, 2, 3, 4 or 5",
    );
  }
  return rows.filter((r) => r[2] === digit).map(toInfo);
}
