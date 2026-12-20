/// CPF: the Receita Federal number of a natural person (11 digits, 2 check digits).
///
/// Import with a prefix: `import 'package:brasil_interface/cpf.dart' as cpf;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _shape = Shape(
  separators: ' .-',
  upper: false,
  pattern: RegExp(r'^[0-9]{11}$'),
);
const String _mask = 'ddd.ddd.ddd-dd';
const List<int> _w1 = [10, 9, 8, 7, 6, 5, 4, 3, 2];
const List<int> _w2 = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2];

// Fiscal region (position 9) to UFs, cpf.R6. Regions 5-8 are unconfirmed in the source.
const Map<String, List<String>> _regions = {
  '0': ['RS'],
  '1': ['DF', 'GO', 'MS', 'MT', 'TO'],
  '2': ['AC', 'AM', 'AP', 'PA', 'RO', 'RR'],
  '3': ['CE', 'MA', 'PI'],
  '4': ['AL', 'PB', 'PE', 'RN'],
  '5': ['BA', 'SE'],
  '6': ['MG'],
  '7': ['ES', 'RJ'],
  '8': ['SP'],
  '9': ['PR', 'SC'],
};

/// What [getInfo] returns for a valid CPF.
final class CpfInfo {
  /// Creates the info of one CPF.
  const CpfInfo({required this.fiscalRegion, required this.states});

  /// The 9th digit: the fiscal region that issued the CPF.
  final String fiscalRegion;

  /// The UFs of that region (cpf.R6). Empty when the table has none.
  final List<String> states;
}

bool _checkDigitsOk(String s) {
  final dv1 = mod11(weightedSum(s.substring(0, 9), _w1));
  final dv2 = mod11(weightedSum(s.substring(0, 10), _w2));
  return dv1 == valueAt(s, 9) && dv2 == valueAt(s, 10);
}

bool _valid(String s) => !allSame(s) && _checkDigitsOk(s);

String _build() {
  final base = randomChars(9, digits);
  final withDv1 = '$base${mod11(weightedSum(base, _w1))}';
  return '$withDv1${mod11(weightedSum(withDv1, _w2))}';
}

/// Whether [value] is a valid CPF: 11 digits after normalisation, both check digits right, and not
/// all the same digit. Never throws for a bad value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _valid(s);
}

/// Formats [value] as `ddd.ddd.ddd-dd`. With [obfuscate], returns `***.ddd.ddd-**`.
/// Checks the shape only, not the check digits.
String format(String value, {bool obfuscate = false}) {
  final s = canonicalOrThrow('cpf.format', value, _shape);
  return mask(_mask, obfuscate ? '***${s.substring(3, 9)}**' : s);
}

/// The canonical form (11 digits) of [value]. Checks the shape only.
String parse(String value) => canonicalOrThrow('cpf.parse', value, _shape);

/// Generates a valid CPF. Test data only: a generated CPF can belong to a real person.
String generate({bool formatted = false}) {
  var s = _build();
  while (!_valid(s)) {
    s = _build();
  }
  return formatted ? mask(_mask, s) : s;
}

/// The fiscal region and its UFs of a valid CPF. Throws `invalid_input` for a bad shape and
/// `invalid_check_digit` for wrong check digits or an all-same value.
CpfInfo getInfo(String value) {
  final s = canonicalOrThrow('cpf.getInfo', value, _shape);
  if (!_valid(s)) {
    throw BrasilInterfaceException(
      ErrorKind.invalidCheckDigit,
      'cpf.getInfo',
      'cpf.getInfo: check digits do not match',
    );
  }
  final region = s[8];
  return CpfInfo(
    fiscalRegion: region,
    states: List.unmodifiable(_regions[region] ?? const <String>[]),
  );
}
