/// Closed set of error kinds: the offline kinds and the network kinds
/// (conventions C-ERR-1, C-ERR-2).
enum ErrorKind {
  /// The value has the wrong type, is empty, or has the wrong shape.
  invalidInput,

  /// A parameter other than the value (UF, code, option) is wrong. Raised
  /// before any request.
  invalidArgument,

  /// A connection or DNS failure, or a reply that could not be read.
  network,

  /// The request ran past its timeout.
  timeout,

  /// HTTP 404 on a lookup that does not map 404 to none.
  notFound,

  /// HTTP 429. Carries `retryAfter` when the reply gave one.
  rateLimited,

  /// Missing or rejected key. No API here uses one.
  auth,

  /// HTTP 5xx, any 3xx, another status, or a body of the wrong shape.
  upstream,
}

/// The one error type of this package (C-ERR-4).
class BrasilInterfaceApiException implements Exception {
  /// Creates an error of [kind] raised by [function].
  const new(
    this.kind,
    this.function,
    this.message, {
    required this.rule,
    this.field,
    this.retryAfter,
  });

  /// The kind, from the closed set (C-ERR-2).
  final ErrorKind kind;

  /// The spec id of the function that raised it, for example
  /// `ibge.listStates`.
  final String function;

  /// English text for developers. Not tested.
  final String message;

  /// The id of the spec rule that failed (C-ERR-3).
  final String rule;

  /// On `invalidArgument`, the spec name of the argument, option or record
  /// field that is wrong (C-ERR-3).
  final String? field;

  /// How long the API asked to wait, on `rateLimited` only, when it said so.
  final Duration? retryAfter;

  @override
  String toString() =>
      'BrasilInterfaceApiException(${kind.name}, $function): $message';
}

/// The error for a bad argument or option, found before any request (C-ERR-4).
/// [field] is the spec name of it.
BrasilInterfaceApiException badArgument(
  String fn,
  String field,
  String rule,
  String message,
) => BrasilInterfaceApiException(
  ErrorKind.invalidArgument,
  fn,
  '$fn: $message',
  rule: rule,
  field: field,
);

/// The error for a value the rules refuse (C-ERR-3). [field] is the spec name
/// of the argument that is wrong.
BrasilInterfaceApiException badInput(
  String fn,
  String field,
  String rule,
  String message,
) => BrasilInterfaceApiException(
  ErrorKind.invalidInput,
  fn,
  '$fn: $message',
  rule: rule,
  field: field,
);
