/// cClassTrib (Código de Classificação Tributária): 6 digits, checked against
/// the 173 codes of the SVRS page (classTrib.R1 to R3).
///
/// Import with a prefix: `import 'package:brasil_interface/class_trib.dart' as class_trib;`
library;

import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/generated/class_trib_data.dart';
import 'package:brasil_interface/src/normalise.dart';

/// What [get] returns for a code of the table.
final class ClassTribInfo {
  /// Creates the record of one code.
  const ClassTribInfo({
    required this.code,
    required this.description,
    required this.cst,
  });

  /// The six-digit code.
  final String code;

  /// The description as printed on the SVRS page.
  final String description;

  /// The CST code: the first three digits (R1).
  final String cst;
}

// C-NORM-3: the ASCII space is the only separator. A dot, a hyphen or any other
// character is invalid (R1).
final Shape _shape = Shape(
  rule: 'classTrib.R1',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^[0-9]{6}$'),
);

/// Whether [value] is one of the 173 codes of the table, after R1 (R2). Never
/// throws for a bad value.
bool isValid(String value) => get(value) != null;

/// The record of a code, or null when [value] is not one of the 173 codes
/// (C-NULL-1). Never throws for a bad value.
ClassTribInfo? get(String value) {
  final s = canonical(value, _shape);
  if (s == null) return null;
  for (final row in classTribClassTrib) {
    if (row.$1 == s) {
      return ClassTribInfo(code: row.$1, description: row.$2, cst: row.$3);
    }
  }
  return null;
}
