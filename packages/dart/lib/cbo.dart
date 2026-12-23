/// CBO 2002: an occupation code of the MTE list, six digits or NNNN-NN
/// (cbo.R1 to R3).
///
/// Import with a prefix: `import 'package:brasil_interface/cbo.dart' as cbo;`
library;

import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/generated/cbo_data.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

const int _hyphenAt =
    4; // the printed form NNNN-NN has its hyphen here (DEC-122)
final RegExp _letterOrNumber = RegExp(r'^[\p{L}\p{N}]$', unicode: true);
final RegExp _sixDigits = RegExp(r'^[0-9]{6}$');

/// One occupation of the list, as [get] returns it (C-NULL-2).
final class CboInfo {
  /// Creates one occupation.
  const new({required this.code, required this.title});

  /// The six digits, `NNNNNN`.
  final String code;

  /// The title, as the MTE prints it.
  final String title;
}

/// Whether [value] is one of the 2,694 codes of the CBO 2002 list (cbo.R1 to
/// R3). Never throws for the value.
bool isValid(String value) => _find(_check(value).$1) != null;

/// `NNNN-NN`. No list check (cbo.R1, R2).
String format(String value) {
  final s = _canonical('cbo.format', value);
  return '${s.substring(0, _hyphenAt)}-${s.substring(_hyphenAt)}';
}

/// The six digits, with no hyphen. No list check (cbo.R1, R2).
String parse(String value) => _canonical('cbo.parse', value);

/// The record of a code in the list, or null when there is none (C-NULL-1).
CboInfo? get(String value) {
  final row = _find(_check(value).$1);
  if (row == null) return null;
  return CboInfo(code: row.$1, title: row.$2);
}

(String, String)? _find(String? key) {
  if (key == null) return null;
  for (final row in cboCbo) {
    if (row.$1 == key) return row;
  }
  return null;
}

String _canonical(String fn, String value) {
  final (key, rule) = _check(value);
  if (key != null) return key;
  throw BrasilInterfaceException(
    ErrorKind.invalidInput,
    fn,
    '$fn: value has the wrong shape',
    rule: rule,
  );
}

/// The six digits of [value], or null and the rule it breaks. The cap and the
/// type give cbo.R1 first (C-NORM-8). A symbol is cbo.R2: the hyphen counts
/// only at index 4. Then a letter, a non-ASCII digit or a wrong length is
/// cbo.R1. The ASCII space is a separator anywhere (C-NORM-3).
(String?, String) _check(String value) {
  final text = bounded(value);
  if (text == null) return (null, 'cbo.R1');
  final spaced = text.replaceAll(' ', '');
  for (final (i, r) in spaced.runes.indexed) {
    final ok = r == 0x2D
        ? i == _hyphenAt
        : _letterOrNumber.hasMatch(String.fromCharCode(r));
    if (!ok) return (null, 'cbo.R2');
  }
  final bare = spaced.replaceAll('-', '');
  return _sixDigits.hasMatch(bare) ? (bare, '') : (null, 'cbo.R1');
}
