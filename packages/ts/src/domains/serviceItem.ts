import { serviceItemSubitems as rows } from "../generated/serviceItemSubitems.js";
import { canonical, type Shape } from "../normalise.js";

/** The record of a service list subitem, as {@link get} returns it (R3). */
export interface ServiceItemInfo {
  /** The subitem code in the `N.NN` form. */
  readonly code: string;
  /** The wording in force. */
  readonly description: string;
}

// C-NORM-3: the space is removed; the dot is part of the code. The item is 1 to 40 with no leading zero (R1).
const SHAPE: Shape = {
  separators: " ",
  upper: false,
  pattern: /^(?:[1-9]|[1-3][0-9]|40)\.[0-9]{2}$/u,
  rule: "serviceItem.R1",
};

/** Whether the value is one of the 200 subitems with a wording (R2). */
export function isValid(value: string): boolean {
  return get(value) !== null;
}

/** The record of a subitem, or `null` when the value is not one of the 200 subitems (C-NULL-1). Never throws. */
export function get(value: string): ServiceItemInfo | null {
  const s = canonical(value, SHAPE);
  if (s === undefined) {
    return null;
  }
  const row = rows.find(([code]) => code === s);
  return row === undefined ? null : { code: row[0], description: row[1] };
}
