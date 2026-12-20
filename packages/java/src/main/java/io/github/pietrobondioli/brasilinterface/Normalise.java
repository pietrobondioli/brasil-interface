package io.github.pietrobondioli.brasilinterface;

import java.util.Optional;
import java.util.regex.Pattern;

/** Input normalisation (C-NORM-2 to C-NORM-8), shared by every domain. */
final class Normalise {
  /** The longest input accepted, in code points (C-NORM-8). */
  private static final int MAX_CODE_POINTS = 256;

  /**
   * What normalisation keeps of one identifier: the separators to drop (C-NORM-3), whether to fold
   * ASCII a-z to upper case (C-NORM-5), and the canonical form the result must match.
   */
  record Shape(String separators, boolean upper, Pattern pattern) {}

  private Normalise() {}

  /** The canonical form of {@code value}, or empty when it has the wrong shape. Never throws. */
  static Optional<String> canonical(String value, Shape shape) {
    if (value == null || value.codePointCount(0, value.length()) > MAX_CODE_POINTS) {
      return Optional.empty();
    }
    String bare = stripSeparators(trim(value), shape.separators());
    String folded = shape.upper() ? foldUpper(bare) : bare;
    return shape.pattern().matcher(folded).matches() ? Optional.of(folded) : Optional.empty();
  }

  /** The canonical form, or {@code INVALID_INPUT} naming {@code fn}. */
  static String require(String fn, String value, Shape shape) {
    return canonical(value, shape)
        .orElseThrow(
            () ->
                new BrasilInterfaceException(
                    ErrorKind.INVALID_INPUT, fn, fn + ": value has the wrong shape"));
  }

  /** Unicode White_Space (C-NORM-2), listed on purpose: String.strip() misses U+00A0 and more. */
  private static boolean isWhiteSpace(char c) {
    return (c >= 0x09 && c <= 0x0D)
        || c == 0x20
        || c == 0x85
        || c == 0xA0
        || c == 0x1680
        || (c >= 0x2000 && c <= 0x200A)
        || c == 0x2028
        || c == 0x2029
        || c == 0x202F
        || c == 0x205F
        || c == 0x3000;
  }

  private static String trim(String s) {
    int start = 0;
    int end = s.length();
    while (start < end && isWhiteSpace(s.charAt(start))) {
      start++;
    }
    while (end > start && isWhiteSpace(s.charAt(end - 1))) {
      end--;
    }
    return s.substring(start, end);
  }

  private static String stripSeparators(String s, String separators) {
    StringBuilder out = new StringBuilder(s.length());
    for (int i = 0; i < s.length(); i++) {
      char c = s.charAt(i);
      if (separators.indexOf(c) < 0) {
        out.append(c);
      }
    }
    return out.toString();
  }

  /** Folds ASCII a-z only (C-NORM-5). Other letters stay and fail the pattern. */
  private static String foldUpper(String s) {
    StringBuilder out = new StringBuilder(s.length());
    for (int i = 0; i < s.length(); i++) {
      char c = s.charAt(i);
      out.append(c >= 'a' && c <= 'z' ? (char) (c - 32) : c);
    }
    return out.toString();
  }
}
