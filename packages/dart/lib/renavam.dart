/// RENAVAM: the national vehicle registry number (11 digits, 1 check digit).
///
/// A 9-digit historical code is padded with `00` on the left (renavam.R3).
/// Import with a prefix:
/// `import 'package:brasil_interface/renavam.dart' as renavam;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _shape = Shape(
  rule: 'renavam.R1',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^[0-9]{9}([0-9]{2})?$'),
);
const List<int> _w = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

/// Check digit of the 10 base digits (R6): `(s * 10) mod 11`, with remainder 10
/// giving 0.
int _checkDigit(String base) {
  final r = (weightedSum(base, _w) * 10) % 11;
  return r == 10 ? 0 : r;
}

/// The canonical 11 digits of [value], with a 9-digit code padded on the left
/// (R3).
String? _padded(String value) {
  final s = canonical(value, _shape);
  return s != null && s.length == 9 ? '00$s' : s;
}

/// Whether [value] is a valid RENAVAM: 11 digits after padding and the check
/// digit right. Never throws for a bad value.
bool isValid(String value) {
  final s = _padded(value);
  return s != null && _checkDigit(s.substring(0, 10)) == valueAt(s, 10);
}

/// Generates a valid RENAVAM with 11 digits. Test data only.
String generate() {
  final base = randomChars(10, digits);
  return '$base${_checkDigit(base)}';
}
