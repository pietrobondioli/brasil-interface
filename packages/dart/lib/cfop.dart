/// CFOP (Código Fiscal de Operações e Prestações): 4 digits, written `X.XXX`,
/// checked against the 619 codes of the table in force (cfop.R1 to R7).
///
/// Import with a prefix: `import 'package:brasil_interface/cfop.dart' as cfop;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/generated/cfop_data.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

/// What [get] returns for a code of the table.
final class CfopInfo {
  /// Creates the record of one code.
  const new({
    required this.code,
    required this.description,
    required this.direction,
    required this.destination,
  });

  /// The code in the `X.XXX` form.
  final String code;

  /// The wording in force (R5).
  final String description;

  /// `inbound` (first digit 1, 2 or 3) or `outbound` (5, 6 or 7).
  final String direction;

  /// `state`, `otherStates` or `abroad`, from the first digit (R4).
  final String destination;
}

// C-NORM-3: the dot and the space are removed. A letter or a symbol is never a
// digit (R2, R1).
final Shape _shape = Shape(
  rule: 'cfop.R1',
  separators: '. ',
  upper: false,
  pattern: RegExp(r'^[0-9]{4}$'),
  steps: const Steps(
    symbol: 'cfop.R2',
    alphabet: 'cfop.R1',
    length: 'cfop.R1',
    chars: digits,
  ),
);

/// Whether [value] is one of the 619 codes of the table, after R1 and R2 (R3).
/// Never throws for a bad value.
bool isValid(String value) => get(value) != null;

/// Formats [value] as `X.XXX` (R6). Checks the shape only, not the table.
String format(String value) =>
    mask('d.ddd', canonicalOrThrow('cfop.format', value, _shape));

/// The 4-digit canonical form of [value] (R7). Checks the shape only, not the
/// table.
String parse(String value) => canonicalOrThrow('cfop.parse', value, _shape);

/// The record of a code of the table, or null when [value] is not one of the
/// 619 codes (C-NULL-1). Never throws for a bad value.
CfopInfo? get(String value) {
  final s = canonical(value, _shape);
  if (s == null) return null;
  for (final row in cfopCfop) {
    if (row.$1.replaceAll('.', '') == s) {
      return CfopInfo(
        code: row.$1,
        description: row.$2,
        direction: row.$3,
        destination: row.$4,
      );
    }
  }
  return null;
}
