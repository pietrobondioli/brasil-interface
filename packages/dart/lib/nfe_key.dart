/// NF-e access key (chave de acesso): 44 characters, a 43-character body and a
/// check digit. Positions 7-18 may be letters (the alphanumeric CNPJ).
///
/// Import with a prefix: `import 'package:brasil_interface/nfe_key.dart' as nfe_key;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

/// What [getInfo] returns for a valid NF-e access key.
final class NfeKeyInfo {
  /// Creates the info of one key.
  const new({
    required this.uf,
    required this.yearMonth,
    required this.issuer,
    required this.model,
    required this.series,
    required this.number,
    required this.emissionType,
    required this.numericCode,
    required this.checkDigit,
  });

  /// Positions 1-2: the IBGE code of the UF of the issuer (cUF).
  final String uf;

  /// Positions 3-6 (AAMM) as `YYYY-MM`, with the year read as `20AA`.
  final String yearMonth;

  /// Positions 7-20: the issuer CNPJ (alphanumeric from July 2026), or a CPF
  /// in some documents.
  final String issuer;

  /// Positions 21-22: the model (55 NF-e, 65 NFC-e, and so on).
  final String model;

  /// Positions 23-25.
  final String series;

  /// Positions 26-34.
  final String number;

  /// Position 35: the type of emission.
  final String emissionType;

  /// Positions 36-43: the numeric code.
  final String numericCode;

  /// Position 44: the check digit (R5).
  final String checkDigit;
}

final Shape _shape = Shape(
  rule: 'nfeKey.R4',
  separators: ' ',
  upper: true,
  pattern: RegExp(r'^[0-9]{6}[A-Z0-9]{12}[0-9]{26}$'),
);
const String _mask = 'dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd';
final RegExp _symbol = RegExp(r'[^\p{L}\p{N}]', unicode: true);
final RegExp _notAlnum = RegExp('[^0-9A-Za-z]');

/// The rule a value of the wrong shape breaks, checked in this order: a symbol
/// (R2), a letter or digit outside the alphabet (R4), a length other than 44
/// or a value over 256 code points (R1), else the layout (R4).
String _brokenRule(String value) {
  final s = bounded(value);
  if (s == null) return 'nfeKey.R1';
  final bare = s.replaceAll(' ', '');
  if (bare.contains(_symbol)) return 'nfeKey.R2';
  if (bare.contains(_notAlnum)) return 'nfeKey.R4';
  return bare.runes.length == 44 ? 'nfeKey.R4' : 'nfeKey.R1';
}

/// The canonical form of [value] (R1 to R4), or `invalid_input` raised by [fn].
String _canonicalOrThrow(String fn, String value) {
  final s = canonical(value, _shape);
  if (s != null) return s;
  throw BrasilInterfaceException(
    ErrorKind.invalidInput,
    fn,
    '$fn: value has the wrong shape',
    rule: _brokenRule(value),
  );
}

/// Whether position 44 is the check digit of the first 43 characters (R5).
bool _checkDigitOk(String s) =>
    valueAt(s, 43) == keyCheckDigit(s.substring(0, 43));

/// Whether [value] is an NF-e access key: 44 characters after normalisation,
/// the layout of R4, and the check digit of R5 right. Never throws for a bad
/// value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _checkDigitOk(s);
}

/// Formats [value] in groups of four separated by spaces (R8). Checks the shape
/// only, not the check digit.
String format(String value) =>
    mask(_mask, _canonicalOrThrow('nfeKey.format', value));

/// The 44-character canonical form of [value] (R9). Checks the shape only.
String parse(String value) => _canonicalOrThrow('nfeKey.parse', value);

/// The fields of a valid NF-e access key. Throws `invalid_input` for a bad
/// shape and `invalid_check_digit` (R5) for a wrong check digit.
NfeKeyInfo getInfo(String value) {
  final s = _canonicalOrThrow('nfeKey.getInfo', value);
  if (!_checkDigitOk(s)) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidCheckDigit,
      'nfeKey.getInfo',
      'nfeKey.getInfo: check digit does not match',
      rule: 'nfeKey.R5',
    );
  }
  return NfeKeyInfo(
    uf: s.substring(0, 2),
    yearMonth: '20${s.substring(2, 4)}-${s.substring(4, 6)}',
    issuer: s.substring(6, 20),
    model: s.substring(20, 22),
    series: s.substring(22, 25),
    number: s.substring(25, 34),
    emissionType: s.substring(34, 35),
    numericCode: s.substring(35, 43),
    checkDigit: s.substring(43),
  );
}
