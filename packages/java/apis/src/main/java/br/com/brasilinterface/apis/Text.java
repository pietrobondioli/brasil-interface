package br.com.brasilinterface.apis;

import java.nio.charset.StandardCharsets;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** Argument checks of the clients: the trim of C-NORM-2, the UF (C-NORM-9) and the 7-digit code. */
final class Text {
  // Unicode White_Space (C-NORM-2), listed on purpose: String.trim stops at U+0020.
  private static final String WS =
      "\\t-\\r \\u0085\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000";
  // The lookbehind starts a trailing run at its first space only. Without it a long run inside the
  // text takes quadratic time.
  private static final Pattern TRIM =
      Pattern.compile("^[" + WS + "]+|(?<![" + WS + "])[" + WS + "]+$");
  private static final Set<String> UFS =
      Set.of(
          "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO"
              .split(" "));
  // Checked before folding: toUpperCase would turn U+017F into S.
  private static final Pattern TWO_LETTERS = Pattern.compile("[A-Za-z]{2}");
  private static final Pattern SEVEN_DIGITS = Pattern.compile("[0-9]{7}");

  private Text() {}

  /** C-NORM-8: at most 256 code points, counted before trim. Null is not over the cap. */
  static boolean withinCap(@Nullable String value) {
    return value == null || value.codePointCount(0, value.length()) <= 256;
  }

  /**
   * C-NORM-1: false when the text has a lone surrogate, which is not valid UTF-8. Null is well
   * formed.
   */
  static boolean wellFormed(@Nullable String value) {
    return value == null || StandardCharsets.UTF_8.newEncoder().canEncode(value);
  }

  /** The value without the C-NORM-2 spaces at its ends, or empty when it is null. */
  static String trimmed(@Nullable String value) {
    return value == null ? "" : TRIM.matcher(value).replaceAll("");
  }

  /** The canonical UF, or {@code invalid_argument} naming {@code fn} (C-NORM-9). */
  static String ufOf(String fn, @Nullable String value) {
    String code = trimmed(value);
    String uf = code.toUpperCase(Locale.ROOT);
    if (!TWO_LETTERS.matcher(code).matches() || !UFS.contains(uf)) {
      throw Http.invalidArgument(fn, "uf", "C-NORM-9", fn + ": uf is not one of the 27 codes");
    }
    return uf;
  }

  /**
   * A code of seven ASCII digits, or {@code invalid_argument} naming {@code fn} (ibge.R2). A value
   * that is not text, or not valid UTF-8, is {@code invalid_input} first (C-NORM-1, DEC-342).
   */
  static String codeOf(String fn, @Nullable String value) {
    if (!withinCap(value)) {
      throw Http.invalidArgument(fn, "code", "C-NORM-8", fn + ": code is over 256 code points");
    }
    if (value == null || !wellFormed(value)) {
      throw Http.invalidInput(fn, "code", "C-NORM-1", fn + ": code is not valid text");
    }
    String code = trimmed(value);
    if (!SEVEN_DIGITS.matcher(code).matches()) {
      throw Http.invalidArgument(fn, "code", "ibge.R2", fn + ": code is not 7 digits");
    }
    return code;
  }
}
