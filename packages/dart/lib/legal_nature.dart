/// Legal nature (natureza jurídica): the 92 codes of the TNJ 2021 table,
/// written `NNN-D` (legalNature.R1 to R14).
///
/// Import with a prefix: `import 'package:brasil_interface/legal_nature.dart' as legal_nature;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/generated/legal_nature_data.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

/// What [get] returns for a code of the table.
final class LegalNatureInfo {
  /// Creates the record of one code.
  const new({
    required this.code,
    required this.description,
    required this.category,
  });

  /// The 4-digit canonical code.
  final String code;

  /// The name as the TNJ 2021 prints it (R9).
  final String description;

  /// The first digit, `1` to `5` (R10).
  final String category;
}

// Every shape failure, a value over the cap or not text included, breaks
// legalNature.R8 (DEC-223, DEC-225).
final Shape _shape = Shape(
  rule: 'legalNature.R8',
  separators: '- ',
  upper: false,
  pattern: RegExp(r'^[0-9]{4}$'),
);

/// Whether [value] is one of the 92 codes of the table (R3). Never throws for a
/// bad value.
bool isValid(String value) => get(value) != null;

/// The record of a code of the table, or null when [value] is not one of the 92
/// codes (C-NULL-1). Never throws for a bad value.
LegalNatureInfo? get(String value) {
  final s = canonical(value, _shape);
  if (s == null) return null;
  for (final row in legalNatureLegalNature) {
    if (row.$1 == s) return _info(row);
  }
  return null;
}

/// The name of a code, or null when [value] is not one of the 92 codes
/// (C-NULL-1).
String? getDescription(String value) => get(value)?.description;

/// Formats [value] as `NNN-D` (R12). Checks the shape only, not the table.
String format(String value) =>
    mask('ddd-d', canonicalOrThrow('legalNature.format', value, _shape));

/// The 4-digit canonical form of [value] (R13). Checks the shape only, not the
/// table.
String parse(String value) =>
    canonicalOrThrow('legalNature.parse', value, _shape);

/// A code of the table, for test data only (C-SIG-5). Never use it as a
/// real code.
String generate() =>
    legalNatureLegalNature[randomIndex(legalNatureLegalNature.length)].$1;

/// The 92 records, in ascending code order (R5, R14).
List<LegalNatureInfo> list() => [
  for (final row in legalNatureLegalNature) _info(row),
];

/// The records of one category, in ascending code order (R10, R14). The
/// category is trimmed (R6). Throws `invalid_argument` naming `category` for
/// anything that is not 1 to 5.
List<LegalNatureInfo> listByCategory(String category) {
  final digit = trim(category);
  if (!legalNatureCategories.containsKey(digit)) {
    throw badArgument(
      'legalNature.listByCategory',
      'category',
      'legalNature.R10',
      'category must be 1, 2, 3, 4 or 5',
    );
  }
  return [
    for (final row in legalNatureLegalNature)
      if (row.$3 == digit) _info(row),
  ];
}

LegalNatureInfo _info((String, String, String) row) =>
    LegalNatureInfo(code: row.$1, description: row.$2, category: row.$3);
