/// Passport: the Brazilian passport number printed in the booklet, 2 letters
/// and 6 digits. It has no check digit (passport.R1 to R7).
///
/// Import with a prefix:
/// `import 'package:brasil_interface/passport.dart' as passport;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _shape = Shape(
  rule: 'passport.R1',
  separators: ' ',
  upper: true,
  pattern: RegExp(r'^[A-Z]{2}[0-9]{6}$'),
);

/// Eight characters: the length R1 asks for.
final Shape _eight = Shape(
  rule: 'passport.R1',
  separators: ' ',
  upper: true,
  pattern: RegExp(r'^.{8}$'),
);

/// The two letters at the start of a value.
final Shape _letters = Shape(
  rule: 'passport.R2',
  separators: ' ',
  upper: true,
  pattern: RegExp('^[A-Z]{2}'),
);

/// Whether [value] is a passport number: two letters and six digits (R1, R2).
/// Never throws for a bad value.
bool isValid(String value) => canonical(value, _shape) != null;

/// The canonical 8-character form of [value], or `invalid_input` raised by
/// [fn]. The rule is R2 when the value has 8 characters and does not start
/// with two letters, and R1 otherwise.
String _canonicalOrThrow(String fn, String value) {
  final s = canonical(value, _shape);
  if (s != null) return s;
  final badLetters =
      canonical(value, _eight) != null && canonical(value, _letters) == null;
  throw BrasilInterfaceException(
    ErrorKind.invalidInput,
    fn,
    '$fn: value has the wrong shape',
    rule: badLetters ? 'passport.R2' : 'passport.R1',
  );
}

/// The canonical 8-character form, with no spaces and in upper case. Checks
/// the shape only.
String format(String value) => _canonicalOrThrow('passport.format', value);

/// The canonical 8-character form of a passport number. Checks the shape only.
String parse(String value) => _canonicalOrThrow('passport.parse', value);

/// A passport number drawn at random (R7): two letters A to Z and six digits.
/// Test data only: the number may belong to a real passport.
String generate() => randomChars(2, upperLetters) + randomChars(6, digits);
