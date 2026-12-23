/// NCM (Nomenclatura Comum do Mercosul): 8 digits, written `NNNN.NN.NN`.
/// `isValid` is membership in the 10,516 items of the Siscomex file (ncm.R1 to
/// R3). `format` and `parse` check the shape only.
///
/// Import with a prefix: `import 'package:brasil_interface/ncm.dart' as ncm;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/generated/ncm_data.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

// C-NORM-3: the dot and the space are removed, at any position. A letter or a
// symbol is invalid (R1).
final Shape _shape = Shape(
  rule: 'ncm.R1',
  separators: '. ',
  upper: false,
  pattern: RegExp(r'^[0-9]{8}$'),
);

const int _codeLength = 8;

final Set<String> _items = {...ncmNcm};

/// A dot counts only in the printed form NNNN.NN.NN, and only on a complete
/// code: 8 characters once the spaces and dots are removed (DEC-244). Never
/// throws.
bool _dotOutOfPlace(String value) {
  final text = bounded(value);
  if (text == null) return false;
  final runes = text.replaceAll(' ', '').runes.toList();
  final dots = [
    for (var i = 0; i < runes.length; i++)
      if (runes[i] == 0x2E) i,
  ];
  final printed = dots.length == 2 && dots[0] == 4 && dots[1] == 7;
  return runes.length - dots.length == _codeLength &&
      dots.isNotEmpty &&
      !printed;
}

/// The canonical form of [value] (R1, R3), or `invalid_input` raised by [fn].
String _canonicalOrThrow(String fn, String value) {
  if (_dotOutOfPlace(value)) {
    throw BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: a dot is not in NNNN.NN.NN',
      rule: 'ncm.R3',
    );
  }
  final s = canonical(value, _shape);
  if (s != null) return s;
  throw BrasilInterfaceException(
    ErrorKind.invalidInput,
    fn,
    '$fn: value has the wrong shape',
    rule: 'ncm.R1',
  );
}

/// Whether [value] is one of the 10,516 items of the table, after R1 (R2).
/// Never throws for a bad value.
bool isValid(String value) {
  if (_dotOutOfPlace(value)) return false;
  final s = canonical(value, _shape);
  return s != null && _items.contains(mask('dddd.dd.dd', s));
}

/// Formats [value] as `NNNN.NN.NN` (R3). Checks the shape only, not the table.
String format(String value) =>
    mask('dddd.dd.dd', _canonicalOrThrow('ncm.format', value));

/// The eight-digit canonical form of [value] (R3). Checks the shape only, not
/// the table.
String parse(String value) => _canonicalOrThrow('ncm.parse', value);
