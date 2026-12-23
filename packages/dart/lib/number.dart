/// Whole numbers in words: `1205` is `mil duzentos e cinco` (number.R1 to
/// R11).
///
/// Import with a prefix:
/// `import 'package:brasil_interface/number.dart' as number;`
library;

import 'package:brasil_interface/src/errors.dart';
import 'package:brasil_interface/src/normalise.dart';

export 'package:brasil_interface/src/errors.dart'
    show BrasilInterfaceException, ErrorKind;

/// The gender of the words (number.R8).
enum Gender {
  /// The default forms.
  masculine,

  /// `um`, `dois` and the hundreds before `mil` turn feminine.
  feminine,
}

/// The spelling of 14 in words (number.R9).
enum Fourteen {
  /// The default spelling.
  quatorze,

  /// The other spelling.
  catorze,
}

const int _maxDigits = 12; // R10: below 10^12
const List<String> _units = [
  '', 'um', 'dois', 'três', 'quatro', 'cinco', 'seis', 'sete', 'oito', //
  'nove', 'dez', 'onze', 'doze', 'treze', '', 'quinze', 'dezesseis', //
  'dezessete', 'dezoito', 'dezenove', //
];
const List<String> _tens = [
  '', '', 'vinte', 'trinta', 'quarenta', 'cinquenta', 'sessenta', 'setenta', //
  'oitenta', 'noventa', //
];
const List<String> _hundreds = [
  '', 'cento', 'duzentos', 'trezentos', 'quatrocentos', 'quinhentos', //
  'seiscentos', 'setecentos', 'oitocentos', 'novecentos', //
];
const List<String> _hundredsFeminine = [
  '', 'cento', 'duzentas', 'trezentas', 'quatrocentas', 'quinhentas', //
  'seiscentas', 'setecentas', 'oitocentas', 'novecentas', //
];

/// The classes, largest first: a power of ten, the word for one and the scale
/// word of any other count (R4, R7).
const List<(int, String, String)> _classes = [
  (1000000000, 'um bilhão', ' bilhões'),
  (1000000, 'um milhão', ' milhões'),
  (1000, 'mil', ' mil'),
  (1, '', ''),
];

final RegExp _digits = RegExp(r'^[0-9]+$');
final RegExp _leadingZeros = RegExp('^0+(?=[0-9])');

/// The whole number in Portuguese words, in lower case. [gender] gives the
/// feminine forms (R8) and [fourteen] the spelling of 14 (R9). Throws
/// `invalid_input` for a value that is not digits (R1, R2) and `out_of_range`
/// for ten to the twelfth or more (R10).
String convertToWords(
  String value, {
  Gender gender = Gender.masculine,
  Fourteen fourteen = Fourteen.quatorze,
}) {
  const fn = 'number.convertToWords';
  final trimmed = bounded(value);
  if (trimmed == null) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: value is over 256 code points',
      rule: 'number.R2',
    );
  }
  if (!_digits.hasMatch(trimmed)) {
    throw const BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: value is not digits',
      rule: 'number.R1',
    );
  }
  final digits = trimmed.replaceFirst(_leadingZeros, '');
  if (digits.length > _maxDigits) {
    throw const BrasilInterfaceException(
      ErrorKind.outOfRange,
      fn,
      '$fn: value is ten to the twelfth or more',
      rule: 'number.R10',
    );
  }
  if (digits == '0') return 'zero';
  return _wordsOf(int.parse(digits), gender, fourteen.name);
}

/// The words of a whole number from 1 to 10^12 - 1, with the joins of R6.
String _wordsOf(int n, Gender gender, String fourteen) {
  final groups = <(int, String)>[];
  for (final (power, one, plural) in _classes) {
    final value = (n ~/ power) % 1000;
    if (value > 0) {
      final scale = power <= 1000 ? gender : Gender.masculine;
      final text = value == 1 && one.isNotEmpty
          ? one
          : '${_classWords(value, scale, fourteen)}$plural';
      groups.add((value, text));
    }
  }
  final out = StringBuffer();
  for (var k = 0; k < groups.length; k++) {
    final (value, text) = groups[k];
    if (k > 0) {
      final last = k == groups.length - 1;
      out.write(last && (value < 100 || value % 100 == 0) ? ' e ' : ' ');
    }
    out.write(text);
  }
  return out.toString();
}

/// A class of value 1 to 999 in words (R5).
String _classWords(int value, Gender gender, String fourteen) {
  if (value == 100) return 'cem';
  final hundreds = value ~/ 100;
  final rest = value % 100;
  final words = <String>[];
  if (hundreds > 0) {
    final table = gender == Gender.feminine ? _hundredsFeminine : _hundreds;
    words.add(table[hundreds]);
  }
  if (rest >= 20) {
    words.add(_tens[rest ~/ 10]);
    if (rest % 10 > 0) words.add(_unitWord(rest % 10, gender, fourteen));
  } else if (rest > 0) {
    words.add(_unitWord(rest, gender, fourteen));
  }
  return words.join(' e ');
}

/// One word for 1 to 19 (R5, R8, R9).
String _unitWord(int n, Gender gender, String fourteen) {
  if (n == 14) return fourteen;
  if (gender == Gender.feminine && n <= 2) return n == 1 ? 'uma' : 'duas';
  return _units[n];
}
