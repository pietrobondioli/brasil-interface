/// PIS (also PASEP, NIT): the worker's social identification number (11
/// digits, 1 check digit).
///
/// Import with a prefix: `import 'package:brasil_interface/pis.dart' as pis;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _shape = Shape(
  rule: 'pis.R1',
  separators: ' .-',
  upper: false,
  pattern: RegExp(r'^[0-9]{11}$'),
  steps: const Steps(
    symbol: 'pis.R2',
    alphabet: 'pis.R1',
    length: 'pis.R1',
    chars: digits,
  ),
);
const String _mask = 'ddd.ddddd.dd-d';
const List<int> _w = [3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

/// The check digit matches (R3-R5), and the value is not `00000000000` (R6).
bool _valid(String s) {
  return s != '00000000000' &&
      mod11(weightedSum(s.substring(0, 10), _w)) == valueAt(s, 10);
}

/// Whether [value] is a valid PIS: 11 digits after normalisation, the check
/// digit right, and not all zeros. Never throws for a bad value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _valid(s);
}

/// Formats [value] as `ddd.ddddd.dd-d`. Checks the shape only, not the check
/// digit.
String format(String value) =>
    mask(_mask, canonicalOrThrow('pis.format', value, _shape));

/// The canonical form (11 digits) of [value]. Checks the shape only.
String parse(String value) => canonicalOrThrow('pis.parse', value, _shape);

/// Generates a valid PIS. Test data only.
String generate({bool formatted = false}) {
  String s;
  do {
    final base = randomChars(10, digits);
    s = '$base${mod11(weightedSum(base, _w))}';
  } while (!_valid(s));
  return formatted ? mask(_mask, s) : s;
}
