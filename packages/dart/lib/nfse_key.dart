/// NFS-e access key (chave de acesso da NFS-e): 50 characters, a 49-character
/// body and a check digit. The issuer (positions 10-23) may be an alphanumeric
/// CNPJ.
///
/// Import with a prefix: `import 'package:brasil_interface/nfse_key.dart' as nfse_key;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

/// What [getInfo] returns for a valid NFS-e access key.
final class NfseKeyInfo {
  /// Creates the info of one key.
  const new({
    required this.municipalityCode,
    required this.environment,
    required this.federalIdKind,
    required this.federalId,
    required this.number,
    required this.yearMonth,
    required this.series,
    required this.randomCode,
    required this.checkDigit,
  });

  /// Positions 1-7: the IBGE municipality code (cMun).
  final String municipalityCode;

  /// Position 8: the environment (ambGer).
  final String environment;

  /// Position 9: `1` for a CPF issuer, `2` for a CNPJ issuer (R5).
  final String federalIdKind;

  /// Positions 10-23: the issuer, a CPF completed with `000` on the left, or a
  /// CNPJ (alphanumeric from July 2026).
  final String federalId;

  /// Positions 24-36: the NFS-e number (nNFSe).
  final String number;

  /// Positions 37-40 (AAMM) as `YYYY-MM`, with the year read as `20AA`.
  final String yearMonth;

  /// Positions 41-45: the series of the DPS.
  final String series;

  /// Positions 46-49: the random code, letters allowed (R6).
  final String randomCode;

  /// Position 50: the check digit (R8).
  final String checkDigit;
}

final Shape _shape = Shape(
  rule: 'nfseKey.R4',
  separators: ' ',
  upper: true,
  pattern: RegExp(r'^[0-9]{9}[A-Z0-9]{12}[0-9]{19}[A-Z0-9]{9}[0-9]$'),
);
final RegExp _cpfDigits = RegExp(r'^[0-9]{11}$');
final RegExp _symbol = RegExp(r'[^\p{L}\p{N}]', unicode: true);
final RegExp _notAlnum = RegExp('[^0-9A-Za-z]');

/// The rule a value of the wrong shape breaks, checked in this order: a symbol
/// (R2), a letter or digit outside the alphabet (R4), a length other than 50
/// or a value over 256 code points (R1), else the layout (R4).
String _brokenRule(String value) {
  final s = bounded(value);
  if (s == null) return 'nfseKey.R1';
  final bare = s.replaceAll(' ', '');
  if (bare.contains(_symbol)) return 'nfseKey.R2';
  if (bare.contains(_notAlnum)) return 'nfseKey.R4';
  return bare.runes.length == 50 ? 'nfseKey.R4' : 'nfseKey.R1';
}

/// Whether the federal identifier of [s] is well formed (R5): position 9 is
/// `1` (CPF) or `2` (CNPJ). A CPF has `000` at 10-12 and 11 digits at 13-23;
/// a CNPJ's letters and digits are already allowed by the shape.
bool _federalIdOk(String s) => switch (s[8]) {
  '1' =>
    s.substring(9, 12) == '000' && _cpfDigits.hasMatch(s.substring(12, 23)),
  '2' => true,
  _ => false,
};

/// The canonical form of [value] (R1 to R4), then the federal identifier (R5),
/// or `invalid_input` raised by [fn].
String _shapeOrThrow(String fn, String value) {
  final s = canonical(value, _shape);
  if (s == null) {
    throw BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: value has the wrong shape',
      rule: _brokenRule(value),
    );
  }
  if (!_federalIdOk(s)) {
    throw BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: the federal identifier has the wrong shape',
      rule: 'nfseKey.R5',
    );
  }
  return s;
}

/// Whether position 50 is the check digit of the first 49 characters (R8).
bool _checkDigitOk(String s) =>
    valueAt(s, 49) == keyCheckDigit(s.substring(0, 49));

/// Whether [value] is an NFS-e access key: 50 characters after normalisation,
/// the layout and federal identifier rules, and the check digit (R8) right.
/// Never throws for a bad value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _federalIdOk(s) && _checkDigitOk(s);
}

/// The 50-character canonical form of [value] (R11). Checks the shape and the
/// federal identifier only, not the check digit.
String parse(String value) => _shapeOrThrow('nfseKey.parse', value);

/// The fields of a valid NFS-e access key. Throws `invalid_input` for a bad
/// shape or federal identifier, and `invalid_check_digit` (R8) for a wrong
/// check digit.
NfseKeyInfo getInfo(String value) {
  final s = _shapeOrThrow('nfseKey.getInfo', value);
  if (!_checkDigitOk(s)) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidCheckDigit,
      'nfseKey.getInfo',
      'nfseKey.getInfo: check digit does not match',
      rule: 'nfseKey.R8',
    );
  }
  return NfseKeyInfo(
    municipalityCode: s.substring(0, 7),
    environment: s.substring(7, 8),
    federalIdKind: s.substring(8, 9),
    federalId: s.substring(9, 23),
    number: s.substring(23, 36),
    yearMonth: '20${s.substring(36, 38)}-${s.substring(38, 40)}',
    series: s.substring(40, 45),
    randomCode: s.substring(45, 49),
    checkDigit: s.substring(49),
  );
}
