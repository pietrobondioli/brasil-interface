/// CNJ process number (Número Único de Processos Judiciais): 20 digits, with 2
/// check digits (mod 97).
///
/// Import with a prefix: `import 'package:brasil_interface/legal_process.dart' as legal_process;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

// Separators (C-NORM-3): hyphen, dot and space. `/` is not a separator.
final Shape _shape = Shape(
  rule: 'legalProcess.R1',
  separators: '-. ',
  upper: false,
  pattern: RegExp(r'^[0-9]{20}$'),
);
const String _mask = 'ddddddd-dd.dddd.d.dd.dddd';

/// [digits] read as one number, mod 97, one digit at a time, so the value
/// never leaves the safe integer range.
int _mod97(String digits) =>
    digits.codeUnits.fold<int>(0, (r, c) => (r * 10 + c - 48) % 97);

/// The check (R4): NNNNNNN AAAA J TR OOOO DD read as one number, mod 97 is 1.
bool _valid(String s) =>
    _mod97('${s.substring(0, 7)}${s.substring(9)}${s.substring(7, 9)}') == 1;

/// Whether [value] is a CNJ process number with correct check digits (R1-R6).
/// Never throws for a bad value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _valid(s);
}

/// Formats as `NNNNNNN-DD.AAAA.J.TR.OOOO`. Checks the shape only, not the check
/// digits (R8). Throws `BrasilInterfaceException` (`invalid_input`) for a value
/// of the wrong shape.
String format(String value) =>
    mask(_mask, canonicalOrThrow('legalProcess.format', value, _shape));

/// Generates a number with correct check digits (R3, R4): the 18 base digits
/// are uniform random, and DD is 98 minus the remainder. Test data only: a
/// generated number can match a real case.
String generate({bool formatted = false}) {
  final base = randomChars(18, digits);
  final dd = (98 - _mod97('${base}00')).toString().padLeft(2, '0');
  final s = '${base.substring(0, 7)}$dd${base.substring(7)}';
  return formatted ? mask(_mask, s) : s;
}
