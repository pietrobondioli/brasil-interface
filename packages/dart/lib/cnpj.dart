/// CNPJ: the registry number of a company (14 characters: 12 base, 2 check digits).
///
/// Positions 1-12 may be letters from the 2026 alphanumeric format. Import with a prefix:
/// `import 'package:brasil_interface/cnpj.dart' as cnpj;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _shape = Shape(
  separators: ' ./-',
  upper: true,
  pattern: RegExp(r'^[0-9A-Z]{12}[0-9]{2}$'),
);
const String _mask = 'dd.ddd.ddd/dddd-dd';
const List<int> _w1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
const List<int> _w2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

bool _checkDigitsOk(String s) {
  final dv1 = mod11(weightedSum(s.substring(0, 12), _w1));
  final dv2 = mod11(weightedSum(s.substring(0, 13), _w2));
  return dv1 == valueAt(s, 12) && dv2 == valueAt(s, 13);
}

String _build() {
  final base = randomChars(12, alnumUpper);
  final withDv1 = '$base${mod11(weightedSum(base, _w1))}';
  return '$withDv1${mod11(weightedSum(withDv1, _w2))}';
}

/// Whether [value] is a valid CNPJ: 14 characters after normalisation and both check digits
/// right. Lower-case letters are read as upper case. Never throws for a bad value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _checkDigitsOk(s);
}

/// Formats [value] as `aa.aaa.aaa/aaaa-dd`. Checks the shape only, not the check digits.
String format(String value) =>
    mask(_mask, canonicalOrThrow('cnpj.format', value, _shape));

/// The canonical form (14 characters) of [value]. Checks the shape only.
String parse(String value) => canonicalOrThrow('cnpj.parse', value, _shape);

/// Generates a valid CNPJ. Test data only: a generated CNPJ can belong to a real company.
String generate({bool formatted = false}) {
  var s = _build();
  while (!_checkDigitsOk(s)) {
    s = _build();
  }
  return formatted ? mask(_mask, s) : s;
}
