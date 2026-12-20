/** Closed set of error kinds (conventions C-ERR-1). */
export type ErrorKind =
  "invalid_input" | "invalid_check_digit" | "invalid_argument" | "unsupported" | "out_of_range";

/** The one error type of this package (C-ERR-4). `function` is the spec id, e.g. `cpf.format`. */
export class BrasilInterfaceError extends Error {
  readonly kind: ErrorKind;
  readonly function: string;

  constructor(kind: ErrorKind, fn: string, message: string) {
    super(message);
    this.name = "BrasilInterfaceError";
    this.kind = kind;
    this.function = fn;
  }
}
