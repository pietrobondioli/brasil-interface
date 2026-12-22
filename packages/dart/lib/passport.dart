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

/// Any value after normalisation, so its length can be counted.
final Shape _any = Shape(
  rule: 'passport.R1',
  separators: ' ',
  upper: true,
  pattern: RegExp(r'^[\s\S]*$'),
);

/// The six digits after the first two characters.
final RegExp _digits6 = RegExp(r'^[0-9]{6}$');

/// Whether [value] is a passport number: two letters and six digits (R1, R2).
/// Never throws for a bad value.
bool isValid(String value) => canonical(value, _shape) != null;

/// The rule a value that fails [_shape] breaks first. R1 is checked first: the
/// length, 8 code points after normalisation, and six digits after the first
/// two. R2 (two letters) is named only when R1 holds. Code points, so `\r`,
/// `\n`, U+2028 and U+2029 count as characters.
String _failedRule(String value) {
  final s = canonical(value, _any);
  if (s == null || s.runes.length != 8) return 'passport.R1';
  final tail = String.fromCharCodes(s.runes.skip(2));
  return _digits6.hasMatch(tail) ? 'passport.R2' : 'passport.R1';
}

/// The canonical 8-character form of [value], or `invalid_input` raised by
/// [fn], with the rule from [_failedRule].
String _canonicalOrThrow(String fn, String value) {
  final s = canonical(value, _shape);
  if (s != null) return s;
  throw BrasilInterfaceException(
    ErrorKind.invalidInput,
    fn,
    '$fn: value has the wrong shape',
    rule: _failedRule(value),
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
