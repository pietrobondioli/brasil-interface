/// Closed set of error kinds (conventions C-ERR-1).
enum ErrorKind {
  /// The value has the wrong type, is empty, or has the wrong shape after normalisation.
  invalidInput,

  /// The shape is right and the check digits are wrong. Only inspect functions raise it.
  invalidCheckDigit,

  /// A parameter other than the value (an option) is wrong. A programming error.
  invalidArgument,

  /// Well-formed input the library has no rule or data for, on purpose.
  unsupported,

  /// A numeric or date value is outside the range the spec supports.
  outOfRange,
}

/// The one error type of this package (C-ERR-4).
class BrasilInterfaceException implements Exception {
  /// Creates an error of [kind] raised by [function].
  const BrasilInterfaceException(this.kind, this.function, this.message);

  /// The kind, from the closed set (C-ERR-1).
  final ErrorKind kind;

  /// The spec id of the function that raised it, for example `cpf.format`.
  final String function;

  /// English text for developers. Not tested.
  final String message;

  @override
  String toString() =>
      'BrasilInterfaceException(${kind.name}, $function): $message';
}
