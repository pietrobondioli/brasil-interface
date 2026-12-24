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
  steps: const Steps(
    symbol: 'nfeKey.R2',
    alphabet: 'nfeKey.R4',
    length: 'nfeKey.R1',
    chars: alnumUpper,
    size: 44,
  ),
);
const String _mask = 'dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd';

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
    mask(_mask, canonicalOrThrow('nfeKey.format', value, _shape));

/// The 44-character canonical form of [value] (R9). Checks the shape only.
String parse(String value) => canonicalOrThrow('nfeKey.parse', value, _shape);

/// The fields of a valid NF-e access key. Throws `invalid_input` for a bad
/// shape and `invalid_check_digit` (R5) for a wrong check digit.
NfeKeyInfo getInfo(String value) {
  final s = canonicalOrThrow('nfeKey.getInfo', value, _shape);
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
