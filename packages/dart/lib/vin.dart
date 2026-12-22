/// VIN (vehicle identification number, chassi): 17 characters. Checks the
/// format and the model year code. Strict mode also checks the 9th position
/// against the North American check digit (vin.R1 to R9).
///
/// Import with a prefix:
/// `import 'package:brasil_interface/vin.dart' as vin;` and
/// `vin.Mode.strict` for the strict mode.
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/mode.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/mode.dart';

final Shape _shape = Shape(
  rule: 'vin.R1',
  separators: ' ',
  upper: true,
  pattern: RegExp(r'^[A-HJ-NPR-Z0-9]{17}$'),
);

/// The model year codes of the 10th position (R4): 30 codes, with no U, Z or
/// 0.
const String _yearCodes = 'ABCDEFGHJKLMNPRSTVWXY123456789';

/// The weight of each position in the check digit (R7). Position 9 has
/// weight 0.
const List<int> _weights = [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2];

/// The value of each letter in the check digit (R8). A digit is its own value.
const Map<String, int> _letterValues = {
  'A': 1,
  'B': 2,
  'C': 3,
  'D': 4,
  'E': 5,
  'F': 6,
  'G': 7,
  'H': 8,
  'J': 1,
  'K': 2,
  'L': 3,
  'M': 4,
  'N': 5,
  'P': 7,
  'R': 9,
  'S': 2,
  'T': 3,
  'U': 4,
  'V': 5,
  'W': 6,
  'X': 7,
  'Y': 8,
  'Z': 9,
};

/// The check digit of the canonical VIN [s] (R7): `X` for remainder 10.
String _checkDigit(String s) {
  var sum = 0;
  for (var i = 0; i < _weights.length; i++) {
    final c = s[i];
    sum += (_letterValues[c] ?? valueAt(c, 0)) * _weights[i];
  }
  final r = sum % 11;
  return r == 10 ? 'X' : '$r';
}

/// Whether [value] is a VIN (R1 to R5). In [Mode.strict] the 9th position must
/// also be the check digit (R6). Never throws for a bad value.
bool isValid(String value, {Mode mode = Mode.permissive}) {
  final s = canonical(value, _shape);
  if (s == null || !_yearCodes.contains(s[9])) return false;
  return mode == Mode.permissive || s[8] == _checkDigit(s);
}
