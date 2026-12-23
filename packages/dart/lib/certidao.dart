/// Codigo Nacional de Matricula (CNM): 16 digits, shown `CCCCCC.L.NNNNNNN-DD`
/// (certidao.R1 to R4). There is no isValid: it is on hold (DEC-2).
///
/// Import with a prefix: `import 'package:brasil_interface/certidao.dart' as certidao;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _shape = Shape(
  rule: 'certidao.R1',
  separators: '',
  upper: false,
  pattern: RegExp(r'^[0-9]{16}$'),
);
const String _mask = 'dddddd.d.ddddddd-dd';
final RegExp _symbol = RegExp(r'[^\p{L}\p{N}]', unicode: true);

/// What [getInfo] returns for a valid CNM (certidao.R8).
final class CertidaoInfo {
  /// Creates the four fields of one CNM.
  const new({
    required this.cns,
    required this.book,
    required this.number,
    required this.checkDigits,
  });

  /// The first 6 digits: the CNS of the registry office.
  final String cns;

  /// The 7th digit: the book, 2 or 3.
  final String book;

  /// Digits 8 to 14: the number of the registration.
  final String number;

  /// The last 2 digits: DD.
  final String checkDigits;

  @override
  String toString() =>
      'CertidaoInfo(cns: $cns, book: $book, number: $number, '
      'checkDigits: $checkDigits)';
}

/// [value] without its three separators when it is exactly the masked form
/// (DEC-292). Otherwise [value] itself, so a separator in any other place still
/// fails.
String _unmask(String value) {
  final t = bounded(value);
  if (t == null) return value;
  final chars = t.runes.toList();
  if (chars.length != _mask.length) return value;
  final out = StringBuffer();
  for (var i = 0; i < chars.length; i++) {
    if (_mask[i] == 'd') {
      out.writeCharCode(chars[i]);
    } else if (chars[i] != _mask.codeUnitAt(i)) {
      return value;
    }
  }
  return out.toString();
}

/// The rule a value of the wrong shape breaks: R2 for a character that is
/// neither a letter nor a number, else R1 (letters, length, non-ASCII digits).
String _ruleOf(String text) {
  final t = bounded(text);
  return t != null && _symbol.hasMatch(t) ? 'certidao.R2' : 'certidao.R1';
}

/// The 16 digits of [value], with the book (R3) checked. Raises
/// `invalid_input` for a wrong shape or book.
String _cnm(String fn, String value) {
  final text = _unmask(value);
  final s = canonical(text, _shape);
  if (s == null) {
    throw BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: value has the wrong shape',
      rule: _ruleOf(text),
    );
  }
  if (s[6] != '2' && s[6] != '3') {
    throw BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: the book is not 2 or 3',
      rule: 'certidao.R3',
    );
  }
  return s;
}

/// The check digits DD of the 14-digit number [n14]: 98 - ((N x 100) mod 97),
/// as two digits (R4).
String _checkDigits(String n14) {
  var r = 0;
  for (final c in n14.codeUnits) {
    r = (r * 10 + c - 48) % 97;
  }
  return (98 - (r * 3) % 97).toString().padLeft(2, '0');
}

/// Formats [value] as `CCCCCC.L.NNNNNNN-DD` (R1 to R3). Checks the shape and
/// the book only, not the check digits (C-SIG-2).
String format(String value) => mask(_mask, _cnm('certidao.format', value));

/// The 16 digits of [value] without the mask (R1 to R3). Does not check the
/// check digits.
String parse(String value) => _cnm('certidao.parse', value);

/// The four fields of a valid CNM. Raises `invalid_input` for a wrong shape or
/// book, and `invalid_check_digit` when DD is not the value R4 gives.
CertidaoInfo getInfo(String value) {
  final s = _cnm('certidao.getInfo', value);
  if (_checkDigits(s.substring(0, 14)) != s.substring(14)) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidCheckDigit,
      'certidao.getInfo',
      'certidao.getInfo: wrong check digits',
      rule: 'certidao.R4',
    );
  }
  return CertidaoInfo(
    cns: s.substring(0, 6),
    book: s[6],
    number: s.substring(7, 14),
    checkDigits: s.substring(14),
  );
}
