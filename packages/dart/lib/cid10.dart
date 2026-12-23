/// CID-10: a code of the CID-10 list, 3 or 4 characters (cid10.R1 to R6).
///
/// Import with a prefix: `import 'package:brasil_interface/cid10.dart' as cid10;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/generated/cid10_data.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

final Shape _shape = Shape(
  rule: 'cid10.R1',
  separators: '. ',
  upper: true,
  pattern: RegExp(r'^[A-Z][0-9]{2}[0-9]?$'),
  steps: const Steps(
    symbol: 'cid10.R2',
    alphabet: 'cid10.R1',
    length: 'cid10.R1',
    chars: alnumUpper,
  ),
);

/// One code of the list, as [get] returns it (C-NULL-2). A flag is null when
/// the source leaves it empty.
final class Cid10Info {
  /// Creates one code.
  const new({
    required this.code,
    required this.description,
    required this.classif,
    required this.restrSexo,
    required this.causaObito,
  });

  /// The code, `AAAD`.
  final String code;

  /// The description.
  final String description;

  /// The CLASSIF flag, or null.
  final String? classif;

  /// The RESTRSEXO flag, or null.
  final String? restrSexo;

  /// The CAUSAOBITO flag, or null.
  final String? causaObito;
}

/// Whether [value] is a code of the CID-10 list (cid10.R1 to R3).
bool isValid(String value) => _find(value) != null;

/// `AAA.D` for four characters and `AAA` for three. No list check (cid10.R1,
/// R2).
String format(String value) {
  final s = canonicalOrThrow('cid10.format', value, _shape);
  return s.length == 4 ? '${s.substring(0, 3)}.${s.substring(3)}' : s;
}

/// The canonical form, `AAA` or `AAAD`, with no dot. No list check.
String parse(String value) => canonicalOrThrow('cid10.parse', value, _shape);

/// The record of a code in the list, or null when there is none (C-NULL-1).
Cid10Info? get(String value) {
  final row = _find(value);
  if (row == null) return null;
  return Cid10Info(
    code: row.$1,
    description: row.$2,
    classif: row.$3,
    restrSexo: row.$4,
    causaObito: row.$5,
  );
}

(String, String, String?, String?, String?)? _find(String value) {
  final key = canonical(value, _shape);
  if (key == null) return null;
  for (final row in cid10Cid10) {
    if (row.$1 == key) return row;
  }
  return null;
}
