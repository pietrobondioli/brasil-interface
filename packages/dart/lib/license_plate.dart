/// Vehicle plate (placa): 7 characters in one of two formats. Mercosul is
/// `AAA1A11`, the legacy format is `AAA1111`. A plate has no check digit.
///
/// Import with a prefix:
/// `import 'package:brasil_interface/license_plate.dart' as license_plate;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

/// The two plate formats (R4, R5). The names are this library's.
enum PlateFormat {
  /// `LLLNLNN`: the format of plates issued under Resolução CONTRAN 969/2022.
  mercosul,

  /// `LLLNNNN`: the older format, still valid.
  legacy,
}

/// What [getFormat] returns for a valid plate.
final class LicensePlateFormat {
  /// Creates the format of one plate.
  const new({required this.format});

  /// `mercosul` or `legacy`.
  final String format;

  @override
  String toString() => 'LicensePlateFormat(format: $format)';
}

const String _letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
final RegExp _plate = RegExp(r'^[A-Z]{3}(?:[0-9][A-Z][0-9]{2}|[0-9]{4})$');
final RegExp _mercosul = RegExp(r'^[A-Z]{3}[0-9][A-Z][0-9]{2}$');

final Shape _shape = Shape(
  rule: 'licensePlate.R4',
  separators: '- ',
  upper: true,
  pattern: _plate,
);

/// Seven letters or digits in any layout. A value that passes it but not
/// [_shape] breaks the layout (R4).
final Shape _characters = Shape(
  rule: 'licensePlate.R1',
  separators: '- ',
  upper: true,
  pattern: RegExp(r'^[A-Z0-9]{7}$'),
);

/// The canonical form of [value], or `invalid_input` raised by [fn]. The rule
/// is R2 or R3 for a bad character, R4 for seven good characters in the wrong
/// layout, and R1 for any other length.
String _plateOrThrow(String fn, String value) => canonicalOrRefuse(
  fn,
  value,
  _shape,
  alnumUpper,
  canonical(value, _characters) != null ? 'licensePlate.R4' : 'licensePlate.R1',
);

/// Whether [value] is a plate in either format (R4, R5). Never throws for a
/// bad value.
bool isValid(String value) => canonical(value, _shape) != null;

/// Formats [value]: the legacy format as `AAA-1111`, Mercosul unchanged.
/// Checks the shape only.
String format(String value) {
  final s = _plateOrThrow('licensePlate.format', value);
  return _mercosul.hasMatch(s) ? s : mask('ddd-dddd', s);
}

/// The format of a valid plate. Raises `invalid_input` for any other value.
LicensePlateFormat getFormat(String value) {
  final s = _plateOrThrow('licensePlate.getFormat', value);
  final kind = _mercosul.hasMatch(s)
      ? PlateFormat.mercosul
      : PlateFormat.legacy;
  return LicensePlateFormat(format: kind.name);
}

/// The Mercosul form of [value] (R5, R10). In a legacy plate the digit at
/// position 5 becomes a letter: 0 is A and 9 is J. Raises `invalid_input` for
/// any other value.
String convertToMercosul(String value) {
  final s = _plateOrThrow('licensePlate.convertToMercosul', value);
  if (_mercosul.hasMatch(s)) return s;
  final letter = String.fromCharCode(0x41 + valueAt(s, 4));
  return '${s.substring(0, 4)}$letter${s.substring(5)}';
}

/// Generates a plate in [plateFormat] (R13): each character is drawn uniformly
/// from its class. Test data only: the plate may belong to a real vehicle.
String generate({
  bool formatted = false,
  PlateFormat plateFormat = PlateFormat.mercosul,
}) {
  final letters = randomChars(3, _letters);
  final plate = switch (plateFormat) {
    PlateFormat.mercosul =>
      '$letters${randomChars(1, digits)}${randomChars(1, _letters)}'
          '${randomChars(2, digits)}',
    PlateFormat.legacy => '$letters${randomChars(4, digits)}',
  };
  return formatted ? format(plate) : plate;
}
