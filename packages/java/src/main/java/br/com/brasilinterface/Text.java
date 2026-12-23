package br.com.brasilinterface;

import org.jspecify.annotations.Nullable;

/** Text helpers: the first letter in upper case, and accents removed (text.R1 to R5). */
public final class Text {
  private static final int MAX_CODE_POINTS = 256; // C-NORM-8, counted as given (DEC-271)
  // C-NORM-10: the letters of the table with their upper-case pairs. Nothing else changes case.
  private static final String LOWER = "abcdefghijklmnopqrstuvwxyzáàâãäçéêíóôõúü";
  private static final String UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZÁÀÂÃÄÇÉÊÍÓÔÕÚÜ";
  // C-NORM-10: accents fold to the base letter, the same case. No Unicode normalisation (DEC-77).
  private static final String ACCENTED = "áàâãäçéêíóôõúüÁÀÂÃÄÇÉÊÍÓÔÕÚÜ";
  private static final String BASE = "aaaaaceeiooouuAAAAACEEIOOOUU";

  private Text() {}

  /**
   * The first letter in upper case, the rest unchanged: {@code josé da silva} is {@code José da
   * silva}.
   */
  public static String capitalize(@Nullable String value) {
    String s = textOf("text.capitalize", value);
    if (s.isEmpty()) {
      return s;
    }
    int first = s.codePointAt(0);
    int at = LOWER.indexOf(first);
    int width = Character.charCount(first);
    String head = at < 0 ? s.substring(0, width) : String.valueOf(UPPER.charAt(at));
    return head + s.substring(width);
  }

  /** The value with the accents of Portuguese letters removed: {@code ação} is {@code acao}. */
  public static String removeAccents(@Nullable String value) {
    String s = textOf("text.removeAccents", value);
    StringBuilder out = new StringBuilder(s.length());
    s.codePoints()
        .forEach(
            c -> {
              int at = ACCENTED.indexOf(c);
              out.append(at < 0 ? Character.toString(c) : String.valueOf(BASE.charAt(at)));
            });
    return out.toString();
  }

  /** The value itself when it is text of at most 256 code points (text.R5). */
  private static String textOf(String fn, @Nullable String value) {
    if (value == null) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT, fn, "text.R5", fn + ": value is not a string");
    }
    if (value.codePointCount(0, value.length()) > MAX_CODE_POINTS) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT, fn, "text.R5", fn + ": value is over 256 code points");
    }
    // C-NORM-1: a lone surrogate is not text. A valid pair reads as one code point, above the
    // surrogate range.
    if (value
        .codePoints()
        .anyMatch(c -> c >= Character.MIN_SURROGATE && c <= Character.MAX_SURROGATE)) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT, fn, "text.R5", fn + ": value has a lone surrogate");
    }
    return value;
  }
}
