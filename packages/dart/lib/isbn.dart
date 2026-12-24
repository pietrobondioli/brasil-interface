/// ISBN: the 13-digit international book number, prefix 978 or 979, with a
/// check digit (isbn.R1 to R8). ISBN-10 is out (DEC-115).
///
/// Import with a prefix: `import 'package:brasil_interface/isbn.dart' as isbn;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

const String _digits = '0123456789';

final Shape _shape = Shape(
  rule: 'isbn.R1',
  separators: '- ',
  upper: false,
  pattern: RegExp(r'^[0-9]{13}$'),
  steps: const Steps(
    symbol: 'isbn.R2',
    alphabet: 'isbn.R2',
    length: 'isbn.R1',
    chars: _digits,
  ),
);

/// The parts of a valid ISBN-13, as [getInfo] gives them.
final class IsbnInfo {
  /// Creates the parts of one ISBN-13.
  const new({
    required this.canonical,
    required this.prefix,
    required this.checkDigit,
  });

  /// The canonical 13 digits (isbn.R8).
  final String canonical;

  /// `978` or `979` (isbn.R3, R8).
  final String prefix;

  /// The check digit, one digit as text (isbn.R8).
  final String checkDigit;
}

/// Whether [value] is an ISBN-13 with a GS1 prefix of 978 or 979 and the right
/// check digit (isbn.R1 to R5). Never throws for a bad value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _prefixOk(s) && _checkDigit(s) == valueAt(s, 12);
}

/// The 13 canonical digits, with no hyphens (isbn.R6). Checks the prefix
/// (isbn.R3), not the check digit (C-SIG-2).
String format(String value) => _checked('isbn.format', value);

/// The 13-digit canonical form (isbn.R7). Checks the prefix (isbn.R3), not the
/// check digit (C-SIG-2).
String parse(String value) => _checked('isbn.parse', value);

/// The canonical digits, or `invalid_input` for a wrong shape (isbn.R1, R2) or
/// a prefix other than 978 or 979 (isbn.R3).
String _checked(String fn, String value) {
  final s = _shaped(fn, value);
  if (!_prefixOk(s)) {
    throw BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: prefix is not 978 or 979',
      rule: 'isbn.R3',
    );
  }
  return s;
}

/// The canonical digits. A character that is neither a digit nor a separator
/// breaks isbn.R2; the length, a value over the cap, breaks isbn.R1.
String _shaped(String fn, String value) => canonicalOrThrow(fn, value, _shape);

/// The canonical form, prefix and check digit of an ISBN-13. Throws
/// `invalid_input` for a wrong shape or a prefix other than 978 or 979
/// (isbn.R3), and `invalid_check_digit` when the prefix is right and the check
/// digit is wrong (isbn.R4).
IsbnInfo getInfo(String value) {
  final s = _shaped('isbn.getInfo', value);
  if (!_prefixOk(s)) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidInput,
      'isbn.getInfo',
      'isbn.getInfo: prefix is not 978 or 979',
      rule: 'isbn.R3',
    );
  }
  if (_checkDigit(s) != valueAt(s, 12)) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidCheckDigit,
      'isbn.getInfo',
      'isbn.getInfo: wrong check digit',
      rule: 'isbn.R4',
    );
  }
  return IsbnInfo(canonical: s, prefix: s.substring(0, 3), checkDigit: s[12]);
}

/// Whether the first three digits are the GS1 prefix 978 or 979 (isbn.R3).
bool _prefixOk(String s) => s.startsWith('978') || s.startsWith('979');

/// The check digit: the first 12 digits weighted 1 and 3 alternately from the
/// left, then (10 - S mod 10) mod 10 (isbn.R4).
int _checkDigit(String s) {
  var sum = 0;
  for (var i = 0; i < 12; i++) {
    sum += valueAt(s, i) * (i.isEven ? 1 : 3);
  }
  return (10 - sum % 10) % 10;
}
