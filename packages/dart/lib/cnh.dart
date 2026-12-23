/// CNH: the Brazilian driving licence number (11 digits, 2 check digits).
///
/// Import with a prefix: `import 'package:brasil_interface/cnh.dart' as cnh;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _shape = Shape(
  rule: 'cnh.R1',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^[0-9]{11}$'),
  steps: const Steps(
    symbol: 'cnh.R3',
    alphabet: 'cnh.R2',
    length: 'cnh.R1',
    chars: digits,
  ),
);
const List<int> _wDv1 = [9, 8, 7, 6, 5, 4, 3, 2, 1];
const List<int> _wDv2 = [1, 2, 3, 4, 5, 6, 7, 8, 9];

/// DV1, then DV2 from it (cnh.R4, R5), for the 9 base digits. Returns
/// `(dv1, dv2)`.
(int, int) _checkDigits(String base) {
  final r1 = weightedSum(base, _wDv1) % 11;
  final dv1 = r1 == 10 ? 0 : r1;
  final dsc = r1 == 10 ? 2 : 0;
  var x2 = weightedSum(base, _wDv2) % 11 - dsc;
  if (x2 < 0) x2 += 11;
  return (dv1, x2 >= 10 ? 0 : x2);
}

bool _valid(String s) {
  final (dv1, dv2) = _checkDigits(s.substring(0, 9));
  return !allSame(s) && dv1 == valueAt(s, 9) && dv2 == valueAt(s, 10);
}

/// Whether [value] is a valid CNH: 11 digits after normalisation, both check
/// digits right, and not all the same digit. Never throws for a bad value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _valid(s);
}

/// The canonical form (11 digits) of [value]. Checks the shape only.
String parse(String value) => canonicalOrThrow('cnh.parse', value, _shape);

/// Generates a valid CNH. Test data only: a generated CNH can belong to a real
/// person.
String generate() {
  while (true) {
    final base = randomChars(9, digits);
    final (dv1, dv2) = _checkDigits(base);
    final s = '$base$dv1$dv2';
    if (_valid(s)) return s;
  }
}
