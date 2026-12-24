/** Closed set of error kinds of the API clients (conventions C-ERR-2 and C-ERR-4). */
export type ApiErrorKind =
  | "network"
  | "timeout"
  | "not_found"
  | "rate_limited"
  | "auth"
  | "upstream"
  | "invalid_argument"
  | "invalid_input";

/** The one error type of this package (C-ERR-4). `function` is the spec id, e.g. `ibge.listStates`. */
export class BrasilInterfaceApiError extends Error {
  readonly kind: ApiErrorKind;
  readonly function: string;
  /** The id of the spec rule that failed, or null when the error does not say. */
  readonly rule: string | null;
  /** On `invalid_argument` and `invalid_input`, the argument or option that is wrong. */
  readonly field: string | null;
  /** On `rate_limited`, how many whole seconds the API asked to wait, when it said so (C-NET-3). */
  readonly retryAfter: number | null;

  constructor(
    kind: ApiErrorKind,
    fn: string,
    message: string,
    {
      rule = null,
      field = null,
      retryAfter = null,
      cause,
    }: {
      rule?: string | null;
      field?: string | null;
      retryAfter?: number | null;
      cause?: unknown;
    } = {},
  ) {
    super(message, { cause });
    this.name = "BrasilInterfaceApiError";
    this.kind = kind;
    this.function = fn;
    this.rule = rule;
    this.field = field;
    this.retryAfter = retryAfter;
  }
}

/** The error for a bad argument or option, found before any request (C-ERR-4). `rule` is the rule it breaks. */
export function badArgument(
  fn: string,
  field: string,
  rule: string,
  message: string,
): BrasilInterfaceApiError {
  return new BrasilInterfaceApiError("invalid_argument", fn, `${fn}: ${message}`, { rule, field });
}

/** The error for a value the service would refuse, found before any request (cep.R9, cep.R13). `rule` is the rule it breaks. */
export function badInput(
  fn: string,
  field: string,
  rule: string,
  message: string,
): BrasilInterfaceApiError {
  return new BrasilInterfaceApiError("invalid_input", fn, `${fn}: ${message}`, { rule, field });
}
