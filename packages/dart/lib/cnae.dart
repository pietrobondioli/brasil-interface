/// CNAE (Classificação Nacional de Atividades Econômicas), subclass level:
/// seven digits, written `NNNN-N/NN`, checked against the 1,332 codes of the
/// table in force (cnae.R1 to R6).
///
/// Import with a prefix: `import 'package:brasil_interface/cnae.dart' as cnae;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/generated/cnae_data.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

/// What [get] returns for a code of the table.
final class CnaeInfo {
  /// Creates the record of one code.
  const new({required this.code, required this.description});

  /// The seven-digit code.
  final String code;

  /// The description as the source serves it (R4).
  final String description;
}

// C-NORM-3: spaces go anywhere. Seven digits, or the printed form (R1, R3).
final Shape _shape = Shape(
  rule: 'cnae.R1',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^(?:[0-9]{7}|[0-9]{4}-[0-9]/[0-9]{2})$'),
);

// Any character but an ASCII letter or digit, the hyphen and the slash (R6,
// step 1).
final RegExp _symbol = RegExp('[^0-9A-Za-z/-]');
final RegExp _letter = RegExp('[A-Za-z]');
final RegExp _printedMark = RegExp('[/-]');

/// The rule a value of the wrong shape breaks, in the order of R6 (DEC-211): a
/// symbol (R3), another character (R1), a hyphen or slash outside the printed
/// form (R3), then the count (R1). Over 256 code points is R1 (C-NORM-8).
String _brokenRule(String value) {
  final bare = (bounded(value) ?? '').replaceAll(' ', '');
  if (bare.contains(_symbol)) return 'cnae.R3';
  if (bare.contains(_letter)) return 'cnae.R1';
  return bare.contains(_printedMark) ? 'cnae.R3' : 'cnae.R1';
}

/// The seven digits of [value], or `invalid_input` raised by [fn].
String _digitsOrThrow(String fn, String value) {
  final s = canonical(value, _shape);
  if (s != null) return s.replaceAll(_printedMark, '');
  throw BrasilInterfaceException(
    ErrorKind.invalidInput,
    fn,
    '$fn: value has the wrong shape',
    rule: _brokenRule(value),
  );
}

/// Whether [value] is one of the 1,332 codes of the table (R2). Never throws
/// for a bad value.
bool isValid(String value) => get(value) != null;

/// Formats [value] as `NNNN-N/NN` (R5). Checks the shape only, not the table.
String format(String value) =>
    mask('dddd-d/dd', _digitsOrThrow('cnae.format', value));

/// The seven-digit canonical form of [value] (R3). Checks the shape only, not
/// the table.
String parse(String value) => _digitsOrThrow('cnae.parse', value);

/// The record of a code of the table, or null when [value] is not one of the
/// 1,332 codes (C-NULL-1). Never throws for a bad value.
CnaeInfo? get(String value) {
  final s = canonical(value, _shape)?.replaceAll(_printedMark, '');
  if (s == null) return null;
  for (final row in cnaeCnae) {
    if (row.$1 == s) {
      return CnaeInfo(code: row.$1, description: row.$2);
    }
  }
  return null;
}
