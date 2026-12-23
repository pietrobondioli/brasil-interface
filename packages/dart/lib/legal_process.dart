/// CNJ process number (Número Único de Processos Judiciais): 20 digits, with 2
/// check digits (mod 97).
///
/// Import with a prefix: `import 'package:brasil_interface/legal_process.dart' as legal_process;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

// Separators (C-NORM-3): hyphen, dot and space. `/` is not a separator.
final Shape _shape = Shape(
  rule: 'legalProcess.R1',
  separators: '-. ',
  upper: false,
  pattern: RegExp(r'^[0-9]{20}$'),
  steps: const Steps(
    symbol: 'legalProcess.R2',
    alphabet: 'legalProcess.R1',
    length: 'legalProcess.R1',
    chars: digits,
  ),
);
const String _mask = 'ddddddd-dd.dddd.d.dd.dddd';

/// [digits] read as one number, mod 97, one digit at a time, so the value
/// never leaves the safe integer range.
int _mod97(String digits) =>
    digits.codeUnits.fold<int>(0, (r, c) => (r * 10 + c - 48) % 97);

/// The check (R4): NNNNNNN AAAA J TR OOOO DD read as one number, mod 97 is 1.
bool _valid(String s) =>
    _mod97('${s.substring(0, 7)}${s.substring(9)}${s.substring(7, 9)}') == 1;

/// What [getInfo] returns for a valid number. Every field is text, leading
/// zeros kept.
final class LegalProcessInfo {
  /// Creates the info of one number.
  const new({
    required this.sequence,
    required this.checkDigits,
    required this.year,
    required this.branch,
    required this.court,
    required this.unit,
  });

  /// Positions 1-7.
  final String sequence;

  /// Positions 8-9.
  final String checkDigits;

  /// Positions 10-13.
  final String year;

  /// Position 14.
  final String branch;

  /// Positions 15-16.
  final String court;

  /// Positions 17-20.
  final String unit;
}

/// Whether [value] is a CNJ process number with correct check digits (R1-R6).
/// Never throws for a bad value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _valid(s);
}

/// The 20 digits of [value], no separators. Checks the shape only, not the
/// check digits. Throws `invalid_input` for a value of the wrong shape.
String parse(String value) =>
    canonicalOrThrow('legalProcess.parse', value, _shape);

/// Splits a valid number into its parts. Throws `invalid_input` for a bad shape
/// (legalProcess.R1) and `invalid_check_digit` when the mod 97 check fails
/// (legalProcess.R4).
LegalProcessInfo getInfo(String value) {
  final s = canonicalOrThrow('legalProcess.getInfo', value, _shape);
  if (!_valid(s)) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidCheckDigit,
      'legalProcess.getInfo',
      'legalProcess.getInfo: check digits do not match',
      rule: 'legalProcess.R4',
    );
  }
  return LegalProcessInfo(
    sequence: s.substring(0, 7),
    checkDigits: s.substring(7, 9),
    year: s.substring(9, 13),
    branch: s.substring(13, 14),
    court: s.substring(14, 16),
    unit: s.substring(16, 20),
  );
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
