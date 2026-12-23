import 'package:brasil_interface/src/errors.dart';

/// What normalisation keeps of one identifier, and the canonical form it must
/// match (C-NORM-2..6).
final class Shape {
  /// Creates the shape of one identifier.
  const new({
    required this.separators,
    required this.upper,
    required this.pattern,
    required this.rule,
  });

  /// Characters removed anywhere in the value (C-NORM-3).
  final String separators;

  /// Folds ASCII a-z to upper case before the check (C-NORM-5).
  final bool upper;

  /// The canonical form, checked after folding. Uses `[0-9]` for digits
  /// (C-NORM-4).
  final RegExp pattern;

  /// The spec rule a wrong shape fails (C-ERR-3).
  final String rule;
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

/// [trim], then each run of C-NORM-2 spaces inside it becomes one U+0020.
String collapse(String s) {
  final out = StringBuffer();
  var gap = false;
  for (final r in s.runes) {
    if (_isWhiteSpace(r)) {
      gap = true;
    } else {
      if (gap && out.isNotEmpty) out.writeCharCode(0x20);
      gap = false;
      out.writeCharCode(r);
    }
  }
  return out.toString();
}

/// [value] trimmed, or null when it is longer than 256 code points before the
/// trim (C-NORM-8).
String? bounded(String value) {
  return value.runes.length > _maxCodePoints ? null : trim(value);
}

/// The canonical form of [value], or null when it is longer than 256 code
/// points, or does not match [shape]. Never throws.
String? canonical(String value, Shape shape) {
  final trimmed = bounded(value);
  if (trimmed == null) return null;
  final out = StringBuffer();
  for (final r in trimmed.runes) {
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
      rule: shape.rule,
    );
  }
  return s;
}

/// [canonical], or `invalid_input` raised by [fn] (a spec id `domain.op`). The
/// rule names what the characters break: `R2` for an ASCII character that is
/// neither a separator nor in [alphabet], `R3` for any other character outside
/// [alphabet] (letters are folded first when [Shape.upper] is set), and
/// [lengthRule] when every character is allowed (C-ERR-3).
String canonicalOrRefuse(
  String fn,
  String value,
  Shape shape,
  String alphabet,
  String lengthRule,
) {
  final s = canonical(value, shape);
  if (s != null) return s;
  throw BrasilInterfaceException(
    ErrorKind.invalidInput,
    fn,
    '$fn: value has the wrong shape',
    rule: _badCharRule(fn, value, shape, alphabet) ?? lengthRule,
  );
}

/// [canonical], or `invalid_input` raised by [fn]. The rule is [charRule] when
/// a character is neither a separator nor in [alphabet] (letters included),
/// and the shape's own rule otherwise (C-ERR-3).
String canonicalOrRefuseChar(
  String fn,
  String value,
  Shape shape,
  String alphabet,
  String charRule,
) {
  final s = canonical(value, shape);
  if (s != null) return s;
  throw BrasilInterfaceException(
    ErrorKind.invalidInput,
    fn,
    '$fn: value has the wrong shape',
    rule: _badCharRule(fn, value, shape, alphabet) == null
        ? shape.rule
        : charRule,
  );
}

/// The rule of the characters of [value] that are neither a separator nor in
/// [alphabet], or null when every character is allowed or the value is over the
/// length cap. An ASCII symbol gives R2 wherever it is, before a letter gives
/// R3, as the steps of the shape run in the TS package.
String? _badCharRule(String fn, String value, Shape shape, String alphabet) {
  final trimmed = bounded(value);
  if (trimmed == null) return null;
  final domain = fn.substring(0, fn.indexOf('.'));
  var outside = false;
  for (final r in trimmed.runes) {
    if (shape.separators.runes.contains(r)) continue;
    final c = shape.upper && r >= 0x61 && r <= 0x7A ? r - 0x20 : r;
    if (alphabet.runes.contains(c)) continue;
    final ascii = c < 0x80;
    final alnum =
        ascii && RegExp('[A-Za-z0-9]').hasMatch(String.fromCharCode(c));
    if (ascii && !alnum) return '$domain.R2';
    outside = true;
  }
  return outside ? '$domain.R3' : null;
}
