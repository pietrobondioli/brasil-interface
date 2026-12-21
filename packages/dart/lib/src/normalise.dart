import 'package:brasil_interface/src/errors.dart';

/// What normalisation keeps of one identifier, and the canonical form it must
/// match (C-NORM-2..6).
final class Shape {
  /// Creates the shape of one identifier.
  const new({
    required this.separators,
    required this.upper,
    required this.pattern,
  });

  /// Characters removed anywhere in the value (C-NORM-3).
  final String separators;

  /// Folds ASCII a-z to upper case before the check (C-NORM-5).
  final bool upper;

  /// The canonical form, checked after folding. Uses `[0-9]` for digits
  /// (C-NORM-4).
  final RegExp pattern;
}

const int _maxCodePoints = 256; // C-NORM-8

/// Unicode White_Space (C-NORM-2), listed on purpose: Dart's `String.trim`
/// also strips U+FEFF.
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

/// The canonical form of [value], or null when it is longer than 256 code
/// points or does not match [shape]. Never throws.
String? canonical(String value, Shape shape) {
  if (value.runes.length > _maxCodePoints) return null;
  final runes = value.runes.toList();
  var start = 0;
  var end = runes.length;
  while (start < end && _isWhiteSpace(runes[start])) {
    start++;
  }
  while (end > start && _isWhiteSpace(runes[end - 1])) {
    end--;
  }
  final out = StringBuffer();
  for (final r in runes.sublist(start, end)) {
    if (shape.separators.runes.contains(r)) continue;
    final fold = shape.upper && r >= 0x61 && r <= 0x7A;
    out.writeCharCode(fold ? r - 0x20 : r);
  }
  final s = out.toString();
  return shape.pattern.hasMatch(s) ? s : null;
}

/// [canonical], or `invalid_input` raised by [fn].
String canonicalOrThrow(String fn, String value, Shape shape) {
  final s = canonical(value, shape);
  if (s == null) {
    throw BrasilInterfaceException(
      ErrorKind.invalidInput,
      fn,
      '$fn: value has the wrong shape',
    );
  }
  return s;
}
