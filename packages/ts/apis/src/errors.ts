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
  /** On `rate_limited`, how many milliseconds the API asked to wait, when it said so. */
  readonly retryAfter: number | null;

  constructor(
    kind: ApiErrorKind,
    fn: string,
    message: string,
    { retryAfter = null, cause }: { retryAfter?: number | null; cause?: unknown } = {},
  ) {
    super(message, { cause });
    this.name = "BrasilInterfaceApiError";
    this.kind = kind;
    this.function = fn;
    this.retryAfter = retryAfter;
  }
}
