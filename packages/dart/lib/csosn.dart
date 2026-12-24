/// CSOSN (Código de Situação da Operação no Simples Nacional): one of the 10
/// codes of Annex III-A (csosn.R1 to R5).
///
/// Import with a prefix: `import 'package:brasil_interface/csosn.dart' as csosn;`
library;

import 'package:brasil_interface/src/normalise.dart';

// The 10 codes of Annex III-A (R3). Spaces are removed anywhere (R2, C-NORM-3).
// The CRT is not checked (R4, a use rule).
final Shape _shape = Shape(
  rule: 'csosn.R3',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^(?:101|102|103|201|202|203|300|400|500|900)$'),
);

/// Whether [value] is one of the 10 CSOSN codes of Annex III-A (R5). Never
/// throws for a bad value.
bool isValid(String value) => canonical(value, _shape) != null;
