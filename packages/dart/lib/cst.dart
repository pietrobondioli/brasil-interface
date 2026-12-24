/// ICMS CST (Código de Situação Tributária): an origin digit from Table A (0 to
/// 8) followed by a Table B code in force (cst.R1 to R5).
///
/// Import with a prefix: `import 'package:brasil_interface/cst.dart' as cst;`
library;

import 'package:brasil_interface/src/normalise.dart';

// R1 and R3 (origin, digit 0 to 8) and R4 (taxation, the 15 codes of Table B in
// force). Spaces are removed anywhere (R2, C-NORM-3).
final Shape _shape = Shape(
  rule: 'cst.R5',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^[0-8](?:00|02|10|15|20|30|40|41|50|51|53|60|61|70|90)$'),
);

/// Whether [value] is an ICMS CST in force (R5). Never throws for a bad value.
bool isValid(String value) => canonical(value, _shape) != null;
