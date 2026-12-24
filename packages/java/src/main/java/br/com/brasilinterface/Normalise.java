package br.com.brasilinterface;

import java.util.Objects;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** Input normalisation (C-NORM-2 to C-NORM-8), shared by every domain. */
final class Normalise {
  /** The longest input accepted, in code points (C-NORM-8). */
  private static final int MAX_CODE_POINTS = 256;

  // The accented letters that fold, and the base letter of each (C-NORM-10).
  private static final String ACCENTED = "áàâãäÁÀÂÃÄçÇéêÉÊíÍóôõÓÔÕúüÚÜ";
  private static final String PLAIN = "aaaaaaaaaa" + "cc" + "eeee" + "ii" + "oooooo" + "uuuu";

  /** One allowed digit, for the {@code chars} of a {@link Steps}. */
  static final Pattern DIGIT = Pattern.compile("[0-9]");

  /** One upper-case letter or digit, for the {@code chars} of a {@link Steps}. */
  static final Pattern UPPER_ALNUM = Pattern.compile("[A-Z0-9]");

  /**
   * The rules of the three normalisation steps a wrong shape can break, checked in this order.
   * {@code size} is the canonical length, when a value of the right alphabet can have another
   * length; without it every wrong length gives {@code length}.
   */
  record Steps(
      String symbol, String alphabet, String length, Pattern chars, @Nullable Integer size) {
    Steps(String symbol, String alphabet, String length, Pattern chars) {
      this(symbol, alphabet, length, chars, null);
    }
  }

  /**
   * What normalisation keeps of one identifier: the separators to drop (C-NORM-3), whether to fold
   * ASCII a-z to upper case (C-NORM-5), the canonical form the result must match, the rule id an
   * input of the wrong shape fails (C-ERR-3), and which rule each step breaks, when the domain
   * names them.
   */
  record Shape(
      String separators, boolean upper, Pattern pattern, String rule, @Nullable Steps steps) {
    Shape(String separators, boolean upper, Pattern pattern, String rule) {
      this(separators, upper, pattern, rule, null);
    }
  }

  private Normalise() {}

  /**
   * The value trimmed (C-NORM-2), or empty when it is null or over 256 code points (C-NORM-1,
   * C-NORM-8).
   */
  static Optional<String> bounded(@Nullable String value) {
    if (value == null || value.codePointCount(0, value.length()) > MAX_CODE_POINTS) {
      return Optional.empty();
    }
    return Optional.of(trim(value));
  }

  /** The canonical form of {@code value}, or empty when it has the wrong shape. Never throws. */
  static Optional<String> canonical(@Nullable String value, Shape shape) {
    return bounded(value).flatMap(trimmed -> match(trimmed, shape));
  }

  /**
   * As {@link #canonical}, with no length cap: for a text argument that is not the value
   * (C-NORM-8).
   */
  static Optional<String> canonicalText(@Nullable String text, Shape shape) {
    return text == null ? Optional.empty() : match(trim(text), shape);
  }

  private static Optional<String> match(String trimmed, Shape shape) {
    String folded = shaped(trimmed, shape);
    return shape.pattern().matcher(folded).matches() ? Optional.of(folded) : Optional.empty();
  }

  /** The value without its separators, and with ASCII a-z folded when the shape says so. */
  private static String shaped(String trimmed, Shape shape) {
    String bare = stripSeparators(trimmed, shape.separators());
    return shape.upper() ? foldUpper(bare) : bare;
  }

  /**
   * The value trimmed, without separators and with ASCII a-z folded when the shape says so, or
   * empty when it is null or over the cap. Not checked against the pattern.
   */
  static Optional<String> folded(@Nullable String value, Shape shape) {
    return bounded(value).map(t -> shaped(t, shape));
  }

  /**
   * The canonical form, or {@code INVALID_INPUT} naming {@code fn} and the rule the value breaks.
   */
  static String require(String fn, @Nullable String value, Shape shape) {
    return canonical(value, shape)
        .orElseThrow(
            () ->
                new BrasilInterfaceException(
                    ErrorKind.INVALID_INPUT,
                    fn,
                    brokenRule(folded(value, shape), shape),
                    fn + ": value has the wrong shape"));
  }

  /**
   * The first step of {@code shape.steps()} that {@code folded} breaks, else the shape's rule. A
   * symbol is any character that is not an ASCII letter or digit (C-NORM-3).
   */
  private static String brokenRule(Optional<String> folded, Shape shape) {
    Steps steps = shape.steps();
    if (steps == null) {
      return shape.rule();
    }
    if (folded.isEmpty()) {
      return steps.length();
    }
    String s = folded.get();
    if (!s.chars().allMatch(c -> c < 128 && Character.isLetterOrDigit(c))) {
      return steps.symbol();
    }
    if (s.chars().anyMatch(c -> !steps.chars().matcher(String.valueOf((char) c)).matches())) {
      return steps.alphabet();
    }
    return Objects.equals(steps.size(), s.length()) ? shape.rule() : steps.length();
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

  /** {@code trim}, then each run of spaces becomes one U+0020 (C-NORM-2). */
  static String collapse(String s) {
    StringBuilder out = new StringBuilder();
    boolean gap = false;
    for (char c : trim(s).toCharArray()) {
      if (isWhiteSpace(c)) {
        gap = true;
      } else {
        if (gap) {
          out.append(' ');
        }
        gap = false;
        out.append(c);
      }
    }
    return out.toString();
  }

  /**
   * The form two names compare in (C-NORM-10): one space between words, no accents, ASCII lower
   * case.
   */
  static String fold(String name) {
    StringBuilder out = new StringBuilder();
    for (char c : collapse(name).toCharArray()) {
      char lower = c >= 'A' && c <= 'Z' ? (char) (c + 32) : c;
      int at = ACCENTED.indexOf(lower);
      out.append(at < 0 ? lower : PLAIN.charAt(at));
    }
    return out.toString();
  }

  /** {@code s} without the C-NORM-2 spaces at its ends. */
  static String trim(String s) {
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
