/// CNS: the Brazilian health card number, 15 digits, definitive (first digit 1
/// or 2) or provisional (7, 8 or 9) (cns.R1 to cns.R7).
///
/// Import with a prefix: `import 'package:brasil_interface/cns.dart' as cns;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _shape = Shape(
  rule: 'cns.R1',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^[0-9]{15}$'),
  steps: const Steps(
    symbol: 'cns.R2',
    alphabet: 'cns.R2',
    length: 'cns.R1',
    chars: digits,
  ),
);
const List<int> _weights = [15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1];

/// Whether [value] is a CNS with the right shape and check digits (cns.R1 to
/// R7). Never throws for a bad value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _checksOk(s);
}

/// The 15 canonical digits, with no mask (DEC-105). Checks the shape only.
String format(String value) => canonicalOrThrow('cns.format', value, _shape);

/// The 15-digit canonical form. Checks the shape only.
String parse(String value) => canonicalOrThrow('cns.parse', value, _shape);

/// The first digit names the type (DEC-104): 1 or 2 is definitive, 7, 8 or 9
/// provisional.
bool _checksOk(String s) {
  final first = s[0];
  if (first == '1' || first == '2') return _definitiveOk(s);
  if (first == '7' || first == '8' || first == '9') {
    return weightedSum(s, _weights) % 11 == 0;
  }
  return false;
}

/// A definitive number: the check digit, or the R5 case where the remainder is
/// 1 (R4 to R6).
bool _definitiveOk(String s) {
  final total = weightedSum(s, _weights.sublist(0, 11));
  if (total % 11 == 1) {
    return s.substring(11, 14) == '001' &&
        valueAt(s, 14) == 11 - (total + 2) % 11;
  }
  return s.substring(11, 14) == '000' && valueAt(s, 14) == mod11(total);
}
