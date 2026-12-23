import 'package:brasil_interface_apis/src/errors.dart';

const Set<String> _ufs = {
  'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT', 'MS', //
  'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', //
  'SP', 'SE', 'TO', //
};
final RegExp _twoLetters = RegExp(r'^[A-Za-z]{2}$');
final RegExp _sevenDigits = RegExp(r'^[0-9]{7}$');

bool _isWhiteSpace(int c) {
  return (c >= 0x09 && c <= 0x0D) ||
      c == 0x20 ||
      c == 0x85 ||
      c == 0xA0 ||
      c == 0x1680 ||
      (c >= 0x2000 && c <= 0x200A) ||
      c == 0x2028 ||
      c == 0x2029 ||
      c == 0x202F ||
      c == 0x205F ||
      c == 0x3000;
}

/// [s] without the C-NORM-2 spaces at its ends.
String trim(String s) {
  final runes = s.runes.toList();
  var start = 0;
  var end = runes.length;
  while (start < end && _isWhiteSpace(runes[start])) {
    start++;
  }
  while (end > start && _isWhiteSpace(runes[end - 1])) {
    end--;
  }
  return String.fromCharCodes(runes.sublist(start, end));
}

/// [s] itself when it has at most 256 code points, counted before [trim]
/// (C-NORM-8). Otherwise [kind] (`invalid_argument` by default) naming [field]
/// and [rule], the domain's R1. A string that is not well-formed is
/// `invalid_input` (C-NORM-1).
String underCap(
  String fn,
  String field,
  String s, {
  required String rule,
  ErrorKind kind = ErrorKind.invalidArgument,
}) {
  if (s.runes.length > 256) {
    throw BrasilInterfaceApiException(
      kind,
      fn,
      '$fn: $field is over 256 code points',
      rule: rule,
      field: field,
    );
  }
  if (!wellFormed(s)) {
    throw BrasilInterfaceApiException(
      ErrorKind.invalidInput,
      fn,
      '$fn: $field is not valid text',
      rule: 'C-NORM-1',
      field: field,
    );
  }
  return s;
}

/// Whether [s] is well-formed Unicode: no surrogate without its pair. Such a
/// string is not text (C-NORM-1).
bool wellFormed(String s) => !s.runes.any((r) => r >= 0xD800 && r <= 0xDFFF);

/// The canonical UF of [value], or `invalid_argument` (C-NORM-9).
String ufOf(String fn, String value) {
  final code = trim(value);
  final uf = code.toUpperCase();
  if (!_twoLetters.hasMatch(code) || !_ufs.contains(uf)) {
    throw badArgument(fn, 'uf', 'C-NORM-9', 'uf is not one of the 27 codes');
  }
  return uf;
}

/// The seven-digit code of [value] (ibge.R2), or `invalid_argument`.
String codeOf(String fn, String value) {
  if (!wellFormed(value)) {
    throw BrasilInterfaceApiException(
      ErrorKind.invalidInput,
      fn,
      '$fn: code is not valid text',
      rule: 'C-NORM-1',
      field: 'code',
    );
  }
  final code = trim(value);
  if (!_sevenDigits.hasMatch(code)) {
    throw badArgument(fn, 'code', 'ibge.R2', 'code is not 7 digits');
  }
  return code;
}
