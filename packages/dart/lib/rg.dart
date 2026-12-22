/// RG (identity card number), per state (UF). SP, RJ and MG have a check
/// digit. Other UFs are checked by shape only (DEC-56).
///
/// Import with a prefix: `import 'package:brasil_interface/rg.dart' as rg;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/normalise.dart';
import 'package:brasil_interface/src/uf.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _sp = Shape(
  rule: 'rg.R2',
  separators: ' .-',
  upper: true,
  pattern: RegExp(r'^[0-9]{8}[0-9X]$'),
);
final Shape _rj = Shape(
  rule: 'rg.R4',
  separators: ' .-',
  upper: true,
  pattern: RegExp(r'^[0-9]{8}$'),
);
final Shape _mg = Shape(
  rule: 'rg.R6',
  separators: ' .-',
  upper: true,
  pattern: RegExp(r'^M?[0-9]{8}$'),
);
final Shape _other = Shape(
  rule: 'rg.R8',
  separators: ' .-',
  upper: true,
  pattern: RegExp(r'^[A-Z0-9]+$'),
);

/// The UFs with a check digit (R3, R5, R7). These are the only ones that can
/// be generated.
const List<String> _checked = ['SP', 'RJ', 'MG'];

/// The masks of the UFs that have one. MG has none.
const Map<String, String> _masks = {'SP': 'dd.ddd.ddd-d', 'RJ': 'd.ddd.ddd-d'};

Shape _shapeOf(String uf) => switch (uf) {
  'SP' => _sp,
  'RJ' => _rj,
  'MG' => _mg,
  _ => _other,
};

/// The canonical code of [uf], or `invalid_argument` with rule rg.R1.
String _uf(String fn, String uf) {
  try {
    return ufOf(fn, uf);
  } on BrasilInterfaceException {
    throw badArgument(fn, 'uf', 'rg.R1', '$fn: uf is not one of the 27 codes');
  }
}

/// [s] with the `M` of MG added when it is absent.
String _withM(String uf, String s) =>
    uf == 'MG' && !s.startsWith('M') ? 'M$s' : s;

/// The canonical value of [value] in [uf], or `invalid_input` raised by [fn]
/// with the rule of the UF.
String _valueOrThrow(String fn, String uf, String value) =>
    _withM(uf, canonicalOrThrow(fn, value, _shapeOf(uf)));

/// The SP check character of eight digits (R3). Remainder 0 gives `0` and
/// remainder 1 gives `X`.
String _spCheck(String d8) {
  final r = weightedSum(d8, const [2, 3, 4, 5, 6, 7, 8, 9]) % 11;
  final k = (11 - r) % 11;
  return k == 10 ? 'X' : '$k';
}

/// The RJ and MG check digit of seven digits (R5, R7).
int _rjDv(String d7) {
  var s = 0;
  for (var i = 0; i < 7; i++) {
    final p = valueAt(d7, i) * (i.isEven ? 2 : 1);
    s += p < 10 ? p : p ~/ 10 + p % 10;
  }
  return (10 - s % 10) % 10;
}

/// Whether the check character of the canonical [s] in [uf] is right. [uf]
/// is SP, RJ or MG.
bool _checkOk(String uf, String s) => switch (uf) {
  'SP' => s[8] == _spCheck(s.substring(0, 8)),
  'RJ' => valueAt(s, 7) == _rjDv(s),
  _ => valueAt(s, 8) == _rjDv(s.substring(1)),
};

/// Whether [value] is an RG of [uf] (R1-R9). With [checkDigit] (the default),
/// SP, RJ and MG also check the check digit. Raises `invalid_argument` for a
/// bad UF, and `unsupported` for a check digit in another UF (R9). Never
/// throws for a bad value.
bool isValid(String value, String uf, {bool checkDigit = true}) {
  final code = _uf('rg.isValid', uf);
  if (checkDigit && !_checked.contains(code)) {
    throw BrasilInterfaceException(
      ErrorKind.unsupported,
      'rg.isValid',
      'rg.isValid: $code has no check digit',
      rule: 'rg.R9',
    );
  }
  final s = canonical(value, _shapeOf(code));
  if (s == null) return false;
  return !checkDigit || _checkOk(code, _withM(code, s));
}

/// Formats [value] of [uf]: SP as `dd.ddd.ddd-d`, RJ as `d.ddd.ddd-d`, and
/// the canonical value for the other UFs (R2, R4, R6, R8). Checks the shape
/// only, not the check digit.
String format(String value, String uf) {
  final code = _uf('rg.format', uf);
  final s = _valueOrThrow('rg.format', code, value);
  final pattern = _masks[code];
  return pattern == null ? s : mask(pattern, s);
}

/// The canonical value of [value] of [uf] (R2, R4, R6, R8). MG always starts
/// with `M`. Checks the shape only.
String parse(String value, String uf) =>
    _valueOrThrow('rg.parse', _uf('rg.parse', uf), value);

/// A random valid value of SP, RJ or MG, in canonical form.
String _random(String uf) {
  if (uf == 'SP') {
    final d = randomChars(8, digits);
    return d + _spCheck(d);
  }
  final d = randomChars(7, digits);
  final check = '${_rjDv(d)}';
  return uf == 'MG' ? 'M$d$check' : '$d$check';
}

/// Generates a value (R10): of [uf] when given, else of SP, RJ or MG picked
/// at random. Only SP, RJ and MG can be generated. Raises `unsupported` for
/// another UF. Test data only: the value may belong to a real person.
String generate({String? uf, bool formatted = false}) {
  final code = uf == null
      ? _checked[randomIndex(_checked.length)]
      : _uf('rg.generate', uf);
  if (!_checked.contains(code)) {
    throw BrasilInterfaceException(
      ErrorKind.unsupported,
      'rg.generate',
      'rg.generate: $code cannot be generated',
      rule: 'rg.R10',
    );
  }
  final s = _random(code);
  final pattern = _masks[code];
  return formatted && pattern != null ? mask(pattern, s) : s;
}
