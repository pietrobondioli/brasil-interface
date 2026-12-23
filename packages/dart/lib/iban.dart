/// IBAN: the Brazilian IBAN, BR, 25 digits, the account type and the holder,
/// 29 characters (iban.R1 to iban.R7).
///
/// Import with a prefix: `import 'package:brasil_interface/iban.dart' as iban;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _shape = Shape(
  rule: 'iban.R1',
  separators: ' ',
  upper: true,
  pattern: RegExp(r'^BR[0-9]{25}[0-9A-Z]{2}$'),
);
const String _mask = 'dddd dddd dddd dddd dddd dddd dddd d';
final RegExp _letter = RegExp('[A-Z]');

// The value up to the end of each part, and the rule a wrong part breaks.
final List<(RegExp, String)> _parts = [
  (RegExp('^BR'), 'iban.R2'),
  (RegExp('^.{2}[0-9]{2}'), 'iban.R3'),
  (RegExp('^.{4}[0-9]{8}'), 'iban.R5'),
  (RegExp('^.{12}[0-9]{5}'), 'iban.R6'),
  (RegExp('^.{17}[0-9]{10}'), 'iban.R7'),
  (RegExp('^.{27}[0-9A-Z]'), 'iban.R8'),
  (RegExp('^.{28}[0-9A-Z]'), 'iban.R9'),
];

/// [canonical], or `invalid_input` with the first rule broken: the length, then
/// each part in order.
String _canonicalOrThrow(String fn, String value) {
  final s = canonical(value, _shape);
  if (s != null) return s;
  final bare = folded(value, _shape);
  throw BrasilInterfaceException(
    ErrorKind.invalidInput,
    fn,
    '$fn: value has the wrong shape',
    rule: bare == null || bare.runes.length != 29
        ? 'iban.R1'
        : _parts.firstWhere((p) => !p.$1.hasMatch(bare)).$2,
  );
}

/// The parts of a valid IBAN, as [getInfo] gives them.
final class IbanInfo {
  /// Creates the parts of one IBAN.
  const new({
    required this.ispb,
    required this.branch,
    required this.account,
    required this.accountType,
    required this.holder,
  });

  /// The 8-digit ISPB of the bank.
  final String ispb;

  /// The 5-digit branch.
  final String branch;

  /// The 10-digit account.
  final String account;

  /// The account type, one character.
  final String accountType;

  /// The holder, one character.
  final String holder;
}

/// Whether [value] is a Brazilian IBAN with the right check pair and mod-97
/// check (iban.R1, R3, R4). Never throws for a bad value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _checkOk(s);
}

/// The canonical form in groups of four, separated by a space.
String format(String value) =>
    mask(_mask, _canonicalOrThrow('iban.format', value));

/// The 29-character canonical form. No check digits.
String parse(String value) => _canonicalOrThrow('iban.parse', value);

/// The ISPB, branch, account, account type and holder of a valid IBAN.
IbanInfo getInfo(String value) {
  final s = _canonicalOrThrow('iban.getInfo', value);
  if (!_checkOk(s)) {
    throw BrasilInterfaceException(
      ErrorKind.invalidCheckDigit,
      'iban.getInfo',
      'iban.getInfo: wrong check digits',
      rule: _pairInRange(s) ? 'iban.R4' : 'iban.R3',
    );
  }
  return IbanInfo(
    ispb: s.substring(4, 12),
    branch: s.substring(12, 17),
    account: s.substring(17, 27),
    accountType: s.substring(27, 28),
    holder: s.substring(28),
  );
}

bool _pairInRange(String s) {
  final pair = int.parse(s.substring(2, 4));
  return pair >= 2 && pair <= 98;
}

bool _checkOk(String s) => _pairInRange(s) && _mod97(s) == 1;

/// The number mod 97 of the IBAN moved to the end, each letter as A=10 to Z=35
/// (R4). Digit by digit, so no overflow.
int _mod97(String s) {
  final rotated = '${s.substring(4)}BR${s.substring(2, 4)}';
  var r = 0;
  for (final c in rotated.split('')) {
    final digitsOf = _letter.hasMatch(c)
        ? (c.codeUnitAt(0) - 55).toString()
        : c;
    for (final d in digitsOf.split('')) {
      r = (r * 10 + int.parse(d)) % 97;
    }
  }
  return r;
}
