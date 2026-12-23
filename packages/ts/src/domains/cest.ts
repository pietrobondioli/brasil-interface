import { mask } from "../digits.js";
import { cestCest as rows } from "../generated/cestCest.js";
import { cestSegments as segments } from "../generated/cestSegments.js";
import { canonical, canonicalOrThrow, type Shape } from "../normalise.js";

// C-NORM-3: the dot and the space are removed. Seven ASCII digits remain (R1, R2, R3).
const SHAPE: Shape = {
  separators: ". ",
  upper: false,
  pattern: /^[0-9]{7}$/u,
  rule: "cest.R1",
  steps: {
    symbol: "cest.R3",
    alphabet: "cest.R1",
    length: "cest.R1",
    chars: /[0-9]/u,
    size: 7,
  },
};

/** Formats the 7 digits as `SS.III.SS` (R7). Does not check the segment list or the items in force (C-SIG-2). Throws {@link BrasilInterfaceError} (`invalid_input`). */
export function format(value: string): string {
  return mask("dd.ddd.dd", canonicalOrThrow("cest.format", value, SHAPE));
}

/** Returns the 7-digit canonical form (R8). Does not check the segment list or the items in force (C-SIG-2). Throws {@link BrasilInterfaceError} (`invalid_input`). */
export function parse(value: string): string {
  return canonicalOrThrow("cest.parse", value, SHAPE);
}

/** One item in force of a CEST code, as {@link get} returns it (R6). */
export interface CestItem {
  /** The annex, in Roman numerals (`II`). */
  readonly annex: string;
  /** The item as printed in the annex (`1.0`). */
  readonly item: string;
  /** The NCM entries as printed, in order (R9). Empty when the item has no NCM. */
  readonly ncm: readonly string[];
  /** The description as printed. */
  readonly description: string;
}

/** The items of each code, built once. The table is already in annex and item order (cest_data.py). */
const itemsByCode = new Map<string, CestItem[]>();
for (const [cest, annex, item, ncm, description] of rows) {
  const code = cest.replace(/\./gu, "");
  const items = itemsByCode.get(code) ?? [];
  items.push({ annex, item, ncm: [...ncm], description });
  itemsByCode.set(code, items);
}

/** The record of a CEST code, as {@link get} returns it (R6). */
export interface CestInfo {
  /** The 7-digit canonical code. */
  readonly cest: string;
  /** The name of the segment (Annex I, R4). */
  readonly segment: string;
  /** The items in force of the code, in annex order (R5). */
  readonly items: readonly CestItem[];
}

/** Whether the value is an item in force in the table of 22/12/2026 (R1 to R5). Never throws. */
export function isValid(value: string): boolean {
  return get(value) !== null;
}

/** The record of a code, or `null` when the code is not an item in force (R4, R5, C-NULL-1). Never throws. */
export function get(value: string): CestInfo | null {
  const s = canonical(value, SHAPE);
  const segment = s === undefined ? undefined : segments.find(([code]) => code === s.slice(0, 2));
  const items = s === undefined ? undefined : itemsByCode.get(s);
  if (s === undefined || segment === undefined || items === undefined) {
    return null;
  }
  return {
    cest: s,
    segment: segment[1],
    items: items.map((item) => ({ ...item, ncm: [...item.ncm] })),
  };
}
