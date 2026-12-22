/**
 * Closed set of error kinds (conventions C-ERR-1). `invalid_input`: the value is the wrong shape. `invalid_check_digit`:
 * the shape is right and the check digit is wrong. `invalid_argument`: a programming error (an option, UF or date
 * argument). `unsupported`: the rules are on hold on purpose (a `DEC-n`). `out_of_range`: a number or date outside the
 * supported range.
 */
export type ErrorKind =
  "invalid_input" | "invalid_check_digit" | "invalid_argument" | "unsupported" | "out_of_range";

/** The one error type of this package (C-ERR-4). `function` is the spec id, e.g. `cpf.format`. */
export class BrasilInterfaceError extends Error {
  readonly kind: ErrorKind;
  readonly function: string;
  /** The id of the spec rule that failed, or null when the error does not say. */
  readonly rule: string | null;
  /** On `invalid_argument`, the argument, option or record field that is wrong. */
  readonly field: string | null;

  constructor(
    kind: ErrorKind,
    fn: string,
    message: string,
    { rule = null, field = null }: { rule?: string | null; field?: string | null } = {},
  ) {
    super(message);
    this.name = "BrasilInterfaceError";
    this.kind = kind;
    this.function = fn;
    this.rule = rule;
    this.field = field;
  }
}

/** The error for a bad argument, option or record field (C-ERR-4). `rule` is the rule it breaks. */
export function badArgument(
  fn: string,
  field: string,
  rule: string,
  message: string,
): BrasilInterfaceError {
  return new BrasilInterfaceError("invalid_argument", fn, `${fn}: ${message}`, { rule, field });
}
