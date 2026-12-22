/// CEP (Brazilian postal code): 8 digits, shown as `00000-000`.
///
/// Import with a prefix: `import 'package:brasil_interface/cep.dart' as cep;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _shape = Shape(
  rule: 'cep.R1',
  separators: ' .-',
  upper: false,
  pattern: RegExp(r'^[0-9]{8}$'),
);
const String _mask = 'ddddd-ddd';

/// Whether [value] is a CEP: 8 digits after normalisation (R1-R5). Checks the
/// shape only, not that the CEP exists. Never throws for a bad value.
bool isValid(String value) => canonical(value, _shape) != null;

/// Formats [value] as `00000-000` (R6). Checks the shape only. The rule is R2
/// for a character that is not allowed, R3 for a letter or other digit, and R1
/// for a wrong length.
String format(String value) => mask(
  _mask,
  canonicalOrRefuse('cep.format', value, _shape, digits, 'cep.R1'),
);

/// Generates 8 random digits (R7). Test data only: the value may be a CEP in
/// use.
String generate({bool formatted = false}) {
  final s = randomChars(8, digits);
  return formatted ? mask(_mask, s) : s;
}
