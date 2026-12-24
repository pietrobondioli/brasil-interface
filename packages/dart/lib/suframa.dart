/// SUFRAMA registration: 8 or 9 digits, the 9th a check digit (suframa.R1 to
/// R5). [generate] returns test data only.
///
/// Import with a prefix: `import 'package:brasil_interface/suframa.dart' as suframa;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _shape = Shape(
  rule: 'suframa.R1',
  separators: '',
  upper: false,
  pattern: RegExp(r'^[0-9]{8,9}$'),
  steps: const Steps(
    symbol: 'suframa.R2',
    alphabet: 'suframa.R1',
    length: 'suframa.R1',
    chars: digits,
  ),
);
const List<int> _w = [9, 8, 7, 6, 5, 4, 3, 2];

/// The check digit of the first 8 digits of [body] (R5).
int _checkDigit(String body) => mod11(weightedSum(body, _w));

/// The 9-digit form: an 8-digit value gets one `0` on the left (R3).
String _nine(String s) => s.length == 8 ? '0$s' : s;

/// Whether the 9-digit form [v] has no `00` prefix (R4) and a right check digit
/// (R5).
bool _valid(String v) =>
    !v.startsWith('00') && valueAt(v, 8) == _checkDigit(v.substring(0, 8));

/// The 9 digits of [fn]'s [value]; a `00` prefix is invalid_input (R4).
String _shaped(String fn, String value) {
  final n = _nine(canonicalOrThrow(fn, value, _shape));
  if (n.startsWith('00')) {
    throw BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: value starts with 00',
      rule: 'suframa.R4',
    );
  }
  return n;
}

/// Whether [value] is a SUFRAMA registration: 8 or 9 digits, no `00` prefix
/// (R4), and the check digit right (R5). Never throws for a bad value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _valid(_nine(s));
}

/// The 9-digit canonical form of [value] (R3). Checks the shape and the `00`
/// prefix (R4), not the check digit (C-SIG-2).
String format(String value) => _shaped('suframa.format', value);

/// The same result as [format]: the sources give no mask.
String parse(String value) => _shaped('suframa.parse', value);

/// A random value that passes [isValid]. Test data only.
String generate() {
  final body =
      (randomIndex(99) + 1).toString().padLeft(2, '0') + randomChars(6, digits);
  return body + _checkDigit(body).toString();
}
