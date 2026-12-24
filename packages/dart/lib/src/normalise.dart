import 'package:brasil_interface/src/errors.dart';

/// The rules of the three normalisation steps a wrong shape can break, checked
/// in this order (DEC-338).
final class Steps {
  /// Creates the steps of one identifier.
  const new({
    required this.symbol,
    required this.alphabet,
    required this.length,
    required this.chars,
    this.size,
  });

  /// C-NORM-3: a character that is neither an ASCII letter nor an ASCII digit.
  final String symbol;

  /// C-NORM-4: an ASCII letter outside [chars].
  final String alphabet;

  /// C-NORM-7, C-NORM-8: the length, or over the cap.
  final String length;

  /// The allowed characters.
  final String chars;

  /// The canonical length, when a value that has it breaks [Shape.rule].
  final int? size;
}

/// What normalisation keeps of one identifier, and the canonical form it must
/// match (C-NORM-2..6).
final class Shape {
  /// Creates the shape of one identifier.
  const new({
    required this.separators,
    required this.upper,
    required this.pattern,
    required this.rule,
    this.steps,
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

  /// The rule of each step; without it every wrong shape fails [rule].
  final Steps? steps;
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

/// [value] trimmed, with no separator and a-z folded when [shape] says so.
/// Null when it is longer than 256 code points.
String? folded(String value, Shape shape) {
  final trimmed = bounded(value);
  if (trimmed == null) return null;
  final out = StringBuffer();
  for (final r in trimmed.runes) {
    if (shape.separators.runes.contains(r)) continue;
    final fold = shape.upper && r >= 0x61 && r <= 0x7A;
    out.writeCharCode(fold ? r - 0x20 : r);
  }
  return out.toString();
}

/// The canonical form of [value], or null when it is longer than 256 code
/// points, or does not match [shape]. Never throws.
String? canonical(String value, Shape shape) {
  final s = folded(value, shape);
  return s != null && shape.pattern.hasMatch(s) ? s : null;
}

final RegExp _notAlnum = RegExp('[^0-9A-Za-z]');

/// The first step of [shape] that the [folded] value [s] breaks, else the rule
/// of the shape.
String _brokenRule(String? s, Shape shape) {
  final steps = shape.steps;
  if (steps == null) return shape.rule;
  if (s == null) return steps.length;
  if (s.contains(_notAlnum)) return steps.symbol;
  if (s.split('').any((c) => !steps.chars.contains(c))) return steps.alphabet;
  return s.length == steps.size ? shape.rule : steps.length;
}

/// [canonical], or `invalid_input` raised by [fn] with the rule [value] breaks.
String canonicalOrThrow(String fn, String value, Shape shape) {
  final s = canonical(value, shape);
  if (s != null) return s;
  throw BrasilInterfaceException(
    ErrorKind.invalidInput,
    fn,
    '$fn: value has the wrong shape',
    rule: _brokenRule(folded(value, shape), shape),
  );
}
