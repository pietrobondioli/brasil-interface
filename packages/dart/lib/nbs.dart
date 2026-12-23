/// NBS (Nomenclatura Brasileira de Serviços): nine digits, the first of them
/// 1, written `N.NNNN.NN.NN`, checked against the 915 codes of the table
/// (nbs.R1 to R4).
///
/// Import with a prefix: `import 'package:brasil_interface/nbs.dart' as nbs;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/generated/nbs_data.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

/// What [get] returns for a code of the table.
final class NbsInfo {
  /// Creates the record of one code.
  const new({required this.code, required this.title});

  /// The nine-digit code.
  final String code;

  /// The title printed on the code's row (R3).
  final String title;
}

// C-NORM-3: the dot and the space are removed. Nine digits, the first of them 1
// (R1, R4).
final Shape _shape = Shape(
  rule: 'nbs.R4',
  separators: '. ',
  upper: false,
  pattern: RegExp(r'^1[0-9]{8}$'),
);

/// Whether [value] is one of the 915 codes of the table (R2). Never throws for
/// a bad value.
bool isValid(String value) => get(value) != null;

/// Formats [value] as `N.NNNN.NN.NN` (R4). Checks the shape only, not the
/// table.
String format(String value) =>
    mask('d.dddd.dd.dd', canonicalOrThrow('nbs.format', value, _shape));

/// The nine-digit canonical form of [value] (R4). Checks the shape only, not
/// the table.
String parse(String value) => canonicalOrThrow('nbs.parse', value, _shape);

/// The record of a code of the table, or null when [value] is not one of the
/// 915 codes (C-NULL-1). Never throws for a bad value.
NbsInfo? get(String value) {
  final s = canonical(value, _shape);
  if (s == null) return null;
  for (final row in nbsCodes) {
    if (row.$1 == s) {
      return NbsInfo(code: row.$1, title: row.$2);
    }
  }
  return null;
}
