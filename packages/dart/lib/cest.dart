/// CEST (Código Especificador da Substituição Tributária): 7 digits, written
/// `SS.III.SS` (cest.R1 to R8). The segment list and the items in force are
/// not checked yet.
///
/// Import with a prefix: `import 'package:brasil_interface/cest.dart' as cest;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

// C-NORM-3: the dot and the space are removed. Seven ASCII digits remain (R1,
// R2, R3).
final Shape _shape = Shape(
  rule: 'cest.R1',
  separators: '. ',
  upper: false,
  pattern: RegExp(r'^[0-9]{7}$'),
);
final RegExp _symbol = RegExp(r'[^\p{L}\p{N}]', unicode: true);

/// The rule a value of the wrong shape breaks: a symbol (R3), else a letter or
/// a length other than 7 or a value over 256 code points (R1).
String _brokenRule(String value) {
  final bare = (bounded(value) ?? '').replaceAll(RegExp('[. ]'), '');
  return bare.contains(_symbol) ? 'cest.R3' : 'cest.R1';
}

/// The canonical form of [value] (R1 to R3), or `invalid_input` raised by [fn].
String _canonicalOrThrow(String fn, String value) {
  final s = canonical(value, _shape);
  if (s != null) return s;
  throw BrasilInterfaceException(
    ErrorKind.invalidInput,
    fn,
    '$fn: value has the wrong shape',
    rule: _brokenRule(value),
  );
}

/// Formats the 7 digits as `SS.III.SS` (R7). Checks the shape only, not the
/// segment list or the items in force (C-SIG-2).
String format(String value) =>
    mask('dd.ddd.dd', _canonicalOrThrow('cest.format', value));

/// The 7-digit canonical form of [value] (R8). Checks the shape only (C-SIG-2).
String parse(String value) => _canonicalOrThrow('cest.parse', value);
