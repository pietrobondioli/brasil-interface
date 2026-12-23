/// State registration (inscricao estadual, IE). Only São Paulo (SP) has rules
/// here; the other 26 UFs raise `unsupported` (ie.R1).
///
/// Import with a prefix:
/// `import 'package:brasil_interface/ie.dart' as ie;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/mode.dart';
import 'package:brasil_interface/src/normalise.dart';
import 'package:brasil_interface/src/uf.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;
export 'package:brasil_interface/src/mode.dart';

// SP only (ie.R2): 12 digits (commercial), or P and 12 digits (rural).
final Shape _shape = Shape(
  rule: 'ie.R2',
  separators: '.-/ ',
  upper: true,
  pattern: RegExp(r'^P?[0-9]{12}$'),
);
const int _commercialLength = 12;
const String _commercialMask = 'ddd.ddd.ddd.ddd';
const String _ruralMask = 'd-dddddddd.d/ddd';
const List<int> _w1 = [1, 3, 4, 5, 6, 7, 8, 10];
const List<int> _w2 = [3, 2, 10, 9, 8, 7, 6, 5, 4, 3, 2];

/// Throws `unsupported` unless [uf] is SP. Runs after the UF check (C-SIG-1).
void _requireSupported(String fn, String uf) {
  if (ufOf(fn, uf) != 'SP') {
    throw BrasilInterfaceException(
      ErrorKind.unsupported,
      fn,
      '$fn: only SP has rules',
      rule: 'ie.R1',
    );
  }
}

/// The last digit of the sum mod 11, so remainder 10 gives 0 (R3, R4, R5).
int _digit(String chars, List<int> weights) =>
    (weightedSum(chars, weights) % 11) % 10;

bool _checkDigitsOk(String s) {
  if (s.length == _commercialLength) {
    return _digit(s, _w1) == valueAt(s, 8) && _digit(s, _w2) == valueAt(s, 11);
  }
  return _digit(s.substring(1), _w1) == valueAt(s, 9);
}

/// Whether [value] is a valid SP registration. [mode] changes nothing: both SP
/// forms are current (ie.R8). Raises `invalid_argument` or `unsupported` for
/// the UF, before the value is read.
bool isValid(String value, String uf, {Mode mode = Mode.permissive}) {
  _requireSupported('ie.isValid', uf);
  final s = canonical(value, _shape);
  return s != null && _checkDigitsOk(s);
}

/// Formats an SP registration with its mask (ie.R7). Checks the shape only.
String format(String value, String uf) {
  _requireSupported('ie.format', uf);
  final s = canonicalOrThrow('ie.format', value, _shape);
  return mask(s.length == _commercialLength ? _commercialMask : _ruralMask, s);
}

/// The canonical form of an SP registration (ie.R6). Checks the shape only.
String parse(String value, String uf) {
  _requireSupported('ie.parse', uf);
  return canonicalOrThrow('ie.parse', value, _shape);
}

/// Generates a valid SP state registration, commercial form (ie.R10). Test data
/// only: it can belong to a real company. Without [uf], draws a supported UF
/// (SP today). Raises `invalid_argument` for a UF that is not one of the 27,
/// and `unsupported` for a UF other than SP.
String generate({String? uf, bool formatted = false}) {
  if (uf != null) _requireSupported('ie.generate', uf);
  final head = randomChars(8, digits);
  final s = '$head${_digit(head, _w1)}${randomChars(2, digits)}';
  final full = '$s${_digit(s, _w2)}';
  return formatted ? mask(_commercialMask, full) : full;
}
