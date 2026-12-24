/// CAEPF (Cadastro de Atividade Econômica da Pessoa Física): 14 digits, shown
/// `XXX.XXX.XXX/XXX-XX`. Its last two digits check the first twelve.
///
/// Import with a prefix: `import 'package:brasil_interface/caepf.dart' as caepf;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _shape = Shape(
  rule: 'caepf.R1',
  separators: ' ./-',
  upper: false,
  pattern: RegExp(r'^[0-9]{14}$'),
  steps: const Steps(
    symbol: 'caepf.R2',
    alphabet: 'caepf.R2',
    length: 'caepf.R1',
    chars: digits,
  ),
);
const String _mask = 'ddd.ddd.ddd/ddd-dd';
const List<int> _w1 = [6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9];
const List<int> _w2 = [5, 6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9];

/// A check digit (R4, R5): the remainder mod 11, with 10 giving 0.
int _dv(int sum) {
  final r = sum % 11;
  return r == 10 ? 0 : r;
}

/// Whether the last two digits of the canonical [s] are right (R4-R6).
bool _valid(String s) {
  final dv1 = _dv(weightedSum(s, _w1));
  final dv2 = _dv(weightedSum('${s.substring(0, 12)}$dv1', _w2));
  return int.parse(s.substring(12)) == (dv1 * 10 + dv2 + 12) % 100;
}

/// Whether [value] is a CAEPF: 14 digits after normalisation, with both check
/// digits right (R1-R6). Never throws for a bad value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _valid(s);
}

/// Formats [value] as `ddd.ddd.ddd/ddd-dd` (R7). Checks the shape only, not
/// the check digits (C-SIG-2).
String format(String value) =>
    mask(_mask, canonicalOrThrow('caepf.format', value, _shape));

/// The canonical 14 digits of [value] (R8). Checks the shape only.
String parse(String value) => canonicalOrThrow('caepf.parse', value, _shape);
