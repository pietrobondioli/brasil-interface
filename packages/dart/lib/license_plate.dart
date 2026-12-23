/// Vehicle plate (placa): 7 characters in one of two formats. Mercosul is
/// `AAA1A11`, the legacy format is `AAA1111`. A plate has no check digit.
///
/// Import with a prefix:
/// `import 'package:brasil_interface/license_plate.dart' as license_plate;`
library;

import 'package:brasil_interface/src/digits.dart';
import 'package:brasil_interface/src/errors.dart';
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

final RegExp _plate = RegExp(r'^[A-Z]{3}(?:[0-9][A-Z][0-9]{2}|[0-9]{4})$');
final RegExp _mercosul = RegExp(r'^[A-Z]{3}[0-9][A-Z][0-9]{2}$');

final Shape _shape = Shape(
  rule: 'licensePlate.R4',
  separators: '- ',
  upper: true,
  pattern: _plate,
);

final RegExp _letterOrDigit = RegExp(r'[\p{L}\p{N}]', unicode: true);

/// The rule a plate breaks first, in the order of ts `brokenRule`: R2 when a
/// character is neither a letter nor a digit, then R3 when a letter or digit is
/// outside `A-Z` and `0-9` (after folding), then R1 for any other length, else
/// R4 (seven good characters in the wrong layout).
String _plateRule(String value) {
  final trimmed = bounded(value);
  if (trimmed == null) return 'licensePlate.R1';
  final chars = <int>[];
  for (final r in trimmed.runes) {
    if (_shape.separators.runes.contains(r)) continue;
    chars.add(r >= 0x61 && r <= 0x7A ? r - 0x20 : r);
  }
  if (chars.any((c) => !_letterOrDigit.hasMatch(String.fromCharCodes([c])))) {
    return 'licensePlate.R2';
  }
  if (chars.any((c) => c >= 0x80)) return 'licensePlate.R3';
  return chars.length == 7 ? 'licensePlate.R4' : 'licensePlate.R1';
}

/// The canonical form of [value], or `invalid_input` raised by [fn] with the
/// rule [_plateRule] gives.
String _plateOrThrow(String fn, String value) {
  final s = canonical(value, _shape);
  if (s != null) return s;
  throw BrasilInterfaceException(
    ErrorKind.invalidInput,
    fn,
    '$fn: value has the wrong shape',
    rule: _plateRule(value),
  );
}

/// Whether [value] is a plate in either format (R4, R5). Never throws for a
/// bad value.
bool isValid(String value) => canonical(value, _shape) != null;

/// Formats [value]: the legacy format as `AAA-1111`, Mercosul unchanged.
/// Checks the shape only.
String format(String value) {
  final s = _plateOrThrow('licensePlate.format', value);
  return _mercosul.hasMatch(s) ? s : mask('ddd-dddd', s);
}

/// The canonical form of a plate valid under R6: 7 characters, uppercase, no
/// separator. No mask is added (R14). Raises `invalid_input` for any other
/// value.
String parse(String value) => _plateOrThrow('licensePlate.parse', value);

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
  final letters = randomChars(3, upperLetters);
  final plate = switch (plateFormat) {
    PlateFormat.mercosul =>
      '$letters${randomChars(1, digits)}${randomChars(1, upperLetters)}'
          '${randomChars(2, digits)}',
    PlateFormat.legacy => '$letters${randomChars(4, digits)}',
  };
  return formatted ? format(plate) : plate;
}
