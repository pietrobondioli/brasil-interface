/// Text: the first letter in upper case, and no accents on Portuguese letters
/// (text.R1 to R5).
///
/// Import with a prefix:
/// `import 'package:brasil_interface/text.dart' as text;`
library;

import 'package:brasil_interface/src/errors.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

const int _maxCodePoints = 256; // C-NORM-8, counted as given (DEC-271)

// C-NORM-10: the letters of the table and their upper case. Nothing else
// changes case.
final Map<String, String> _toUpper = Map.fromIterables(
  'abcdefghijklmnopqrstuvwxyzáàâãäçéêíóôõúü'.split(''),
  'ABCDEFGHIJKLMNOPQRSTUVWXYZÁÀÂÃÄÇÉÊÍÓÔÕÚÜ'.split(''),
);

// C-NORM-10: accents fold to the base letter, the same case. No Unicode
// normalisation (DEC-77).
final Map<String, String> _toBase = Map.fromIterables(
  'áàâãäçéêíóôõúüÁÀÂÃÄÇÉÊÍÓÔÕÚÜ'.split(''),
  'aaaaaceeiooouuAAAAACEEIOOOUU'.split(''),
);

/// The first letter in upper case, the rest unchanged: `josé da silva` is
/// `José da silva`. Throws `invalid_input` for a value over 256 code points
/// (text.R5).
String capitalize(String value) {
  final s = _textOf('text.capitalize', value);
  if (s.isEmpty) return s;
  final first = String.fromCharCodes([s.runes.first]);
  return (_toUpper[first] ?? first) + s.substring(first.length);
}

/// The value with the accents of Portuguese letters removed: `ação` is `acao`.
/// Throws `invalid_input` for a value over 256 code points (text.R5).
String removeAccents(String value) {
  final s = _textOf('text.removeAccents', value);
  return s.split('').map((c) => _toBase[c] ?? c).join();
}

String _textOf(String fn, String value) {
  if (value.runes.length > _maxCodePoints) {
    throw BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: value is over 256 code points',
      rule: 'text.R5',
    );
  }
  // C-NORM-1: a lone surrogate is not text. A valid pair is one rune.
  if (value.runes.any((r) => r >= 0xD800 && r <= 0xDFFF)) {
    throw BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: value has a lone surrogate',
      rule: 'text.R5',
    );
  }
  return value;
}
