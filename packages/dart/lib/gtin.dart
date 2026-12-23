/// GTIN: the global trade item number, 8, 12, 13 or 14 digits, the last one a
/// check digit (gtin.R1 to R6).
///
/// Import with a prefix: `import 'package:brasil_interface/gtin.dart' as gtin;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _shape = Shape(
  rule: 'gtin.R1',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^(?:[0-9]{8}|[0-9]{12,14})$'),
);

/// The parts of a valid GTIN, as [getInfo] gives them.
final class GtinInfo {
  /// Creates the parts of one GTIN.
  const new({
    required this.type,
    required this.value,
    required this.checkDigit,
  });

  /// `GTIN-8`, `GTIN-12`, `GTIN-13` or `GTIN-14`, by length (gtin.R5).
  final String type;

  /// The canonical digits (gtin.R5).
  final String value;

  /// The check digit, one digit as text (gtin.R5).
  final String checkDigit;
}

/// Whether [value] has 8, 12, 13 or 14 digits after normalisation and the right
/// check digit (gtin.R1 to R4). Never throws for a bad value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _checkOk(s);
}

/// The type, canonical value and check digit of a valid GTIN. Throws
/// `invalid_input` for a wrong length (gtin.R1), and `invalid_check_digit`
/// when the length is right and the check digit is wrong (gtin.R3).
GtinInfo getInfo(String value) {
  final s = canonicalOrThrow('gtin.getInfo', value, _shape);
  if (!_checkOk(s)) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidCheckDigit,
      'gtin.getInfo',
      'gtin.getInfo: wrong check digit',
      rule: 'gtin.R3',
    );
  }
  return GtinInfo(
    type: 'GTIN-${s.length}',
    value: s,
    checkDigit: s[s.length - 1],
  );
}

/// The check digit of [data], the digits before the last one: weights 3 and 1
/// counting from the right, then (10 - S mod 10) mod 10 (gtin.R2, R3).
int _checkDigit(String data) {
  var sum = 0;
  for (var i = 0; i < data.length; i++) {
    sum += valueAt(data, i) * ((data.length - i).isOdd ? 3 : 1);
  }
  return (10 - sum % 10) % 10;
}

bool _checkOk(String s) =>
    _checkDigit(s.substring(0, s.length - 1)) == valueAt(s, s.length - 1);
