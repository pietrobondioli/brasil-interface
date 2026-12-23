/// CST IBS/CBS (Código de Situação Tributária): 3 digits, checked against the
/// 18 codes of the SVRS page (cstIbsCbs.R1 to R3).
///
/// Import with a prefix: `import 'package:brasil_interface/cst_ibs_cbs.dart' as cst_ibs_cbs;`
library;

import 'package:brasil_interface/src/generated/cst_ibs_cbs_data.dart';
import 'package:brasil_interface/src/normalise.dart';

/// What [get] returns for a code of the table.
final class CstIbsCbsInfo {
  /// Creates the record of one code.
  const new({
    required this.code,
    required this.description,
    required this.validFrom,
    required this.validUntil,
  });

  /// The three-digit code.
  final String code;

  /// The description as printed on the SVRS page.
  final String description;

  /// The first day the code is valid, as YYYY-MM-DD.
  final String validFrom;

  /// The last day the code is valid, as YYYY-MM-DD, or null while it is in
  /// force (DEC-245).
  final String? validUntil;
}

// C-NORM-3: the ASCII space is the only separator. A dot, a hyphen or any other
// character is invalid (R1).
final Shape _shape = Shape(
  rule: 'cstIbsCbs.R1',
  separators: ' ',
  upper: false,
  pattern: RegExp(r'^[0-9]{3}$'),
);

/// Whether [value] is one of the 18 codes of the table, after R1 (R2). Never
/// throws for a bad value.
bool isValid(String value) => get(value) != null;

/// The record of a code, or null when [value] is not one of the 18 codes
/// (C-NULL-1). Never throws for a bad value.
CstIbsCbsInfo? get(String value) {
  final s = canonical(value, _shape);
  if (s == null) return null;
  for (final row in cstIbsCbsCstIbsCbs) {
    if (row.$1 == s) {
      return CstIbsCbsInfo(
        code: row.$1,
        description: row.$2,
        validFrom: row.$3,
        validUntil: row.$4,
      );
    }
  }
  return null;
}
