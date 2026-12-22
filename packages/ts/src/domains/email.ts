import { bounded } from "../normalise.js";

// The WHATWG "valid e-mail address" production (rule email.R3, with the label length of email.R4). Syntax only.
const PATTERN =
  /^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$/u;

/**
 * Tells whether the value is an e-mail address by the WHATWG syntax: a local part, one `@`, and a
 * domain of labels of 1 to 63 ASCII characters. Checks syntax only, not that the domain or mailbox
 * exists. Case is not significant. Never throws because of the value; a non-string value gives `false`.
 */
export function isValid(value: string): boolean {
  const s = bounded(value);
  return s !== undefined && PATTERN.test(s);
}
