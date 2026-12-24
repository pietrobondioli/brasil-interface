/// CEI (Cadastro Específico do INSS): 12 digits, shown
/// `XX.XXX.XXXXX/XX`. Its last digit is a check digit.
///
/// Import with a prefix: `import 'package:brasil_interface/cei.dart' as cei;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _shape = Shape(
  rule: 'cei.R1',
  separators: ' ./-',
  upper: false,
  pattern: RegExp(r'^[0-9]{12}$'),
  steps: const Steps(
    symbol: 'cei.R2',
    alphabet: 'cei.R2',
    length: 'cei.R1',
    chars: digits,
  ),
);
const String _mask = 'dd.ddd.ddddd/dd';
const List<int> _w = [7, 4, 1, 8, 5, 2, 1, 6, 3, 7, 4];

/// Whether the last digit of the canonical [s] is right (R3).
bool _valid(String s) {
  final sum = weightedSum(s, _w);
  final t = (sum ~/ 10) % 10 + sum % 10;
  return valueAt(s, 11) == (10 - t % 10) % 10;
}

/// Whether [value] is a CEI: 12 digits after normalisation, with the check
/// digit right (R1-R3). Never throws for a bad value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _valid(s);
}

/// Formats [value] as `dd.ddd.ddddd/dd` (R4). Checks the shape only, not the
/// check digit (C-SIG-2).
String format(String value) =>
    mask(_mask, canonicalOrThrow('cei.format', value, _shape));

/// The canonical 12 digits of [value] (R5). Checks the shape only.
String parse(String value) => canonicalOrThrow('cei.parse', value, _shape);
