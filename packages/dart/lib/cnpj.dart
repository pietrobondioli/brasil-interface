/// CNPJ: the registry number of a company (14 characters: 12 base, 2 check
/// digits).
///
/// Positions 1-12 may be letters from the 2026 alphanumeric format. Import with
/// a prefix: `import 'package:brasil_interface/cnpj.dart' as cnpj;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _shape = Shape(
  rule: 'cnpj.R1',
  separators: ' ./-',
  upper: true,
  pattern: RegExp(r'^[0-9A-Z]{12}[0-9]{2}$'),
  steps: const Steps(
    symbol: 'cnpj.R2',
    alphabet: 'cnpj.R1',
    length: 'cnpj.R1',
    chars: alnumUpper,
  ),
);
const String _mask = 'dd.ddd.ddd/dddd-dd';
const List<int> _w1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
const List<int> _w2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

/// The rule of the first wrong check digit (R5, then R6), or null when both
/// match. CNPJ has no all-same rule.
String? _wrongDigitRule(String s) {
  if (mod11(weightedSum(s.substring(0, 12), _w1)) != valueAt(s, 12)) {
    return 'cnpj.R5';
  }
  if (mod11(weightedSum(s.substring(0, 13), _w2)) != valueAt(s, 13)) {
    return 'cnpj.R6';
  }
  return null;
}

/// What [getInfo] returns for a valid CNPJ.
final class CnpjInfo {
  /// Creates the info of one CNPJ.
  const new({
    required this.root,
    required this.branch,
    required this.checkDigits,
  });

  /// Positions 1-8, upper case.
  final String root;

  /// Positions 9-12, upper case.
  final String branch;

  /// Positions 13-14: the two check digits.
  final String checkDigits;
}

/// Whether [value] is a valid CNPJ: 14 characters after normalisation and both
/// check digits right. Lower-case letters are read as upper case. Never throws
/// for a bad value.
bool isValid(String value) {
  final s = canonical(value, _shape);
  return s != null && _wrongDigitRule(s) == null;
}

/// Formats [value] as `aa.aaa.aaa/aaaa-dd`. Checks the shape only, not the
/// check digits.
String format(String value) =>
    mask(_mask, canonicalOrThrow('cnpj.format', value, _shape));

/// The canonical form (14 characters) of [value]. Checks the shape only.
String parse(String value) => canonicalOrThrow('cnpj.parse', value, _shape);

/// The root, branch and check digits of a valid CNPJ (cnpj.R12). Throws
/// `invalid_input` for a bad shape (cnpj.R1), and `invalid_check_digit` naming
/// cnpj.R5 or cnpj.R6 when a check digit is wrong.
CnpjInfo getInfo(String value) {
  final s = canonicalOrThrow('cnpj.getInfo', value, _shape);
  final rule = _wrongDigitRule(s);
  if (rule != null) {
    throw BrasilInterfaceException(
      ErrorKind.invalidCheckDigit,
      'cnpj.getInfo',
      'cnpj.getInfo: check digits do not match',
      rule: rule,
    );
  }
  return CnpjInfo(
    root: s.substring(0, 8),
    branch: s.substring(8, 12),
    checkDigits: s.substring(12),
  );
}

/// Generates a valid CNPJ. Test data only: a generated CNPJ can belong to a
/// real company.
String generate({bool formatted = false}) {
  final base = randomChars(12, alnumUpper);
  final withDv1 = '$base${mod11(weightedSum(base, _w1))}';
  final s = '$withDv1${mod11(weightedSum(withDv1, _w2))}';
  return formatted ? mask(_mask, s) : s;
}
