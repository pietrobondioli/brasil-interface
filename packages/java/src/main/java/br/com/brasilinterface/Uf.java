package br.com.brasilinterface;

import java.util.Locale;
import java.util.Set;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** The 27 UF codes (C-NORM-9). */
final class Uf {
  private static final Set<String> CODES =
      Set.of(
          "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO"
              .split(" "));
  // Checked before folding: toUpperCase would turn U+017F into S.
  private static final Pattern TWO_LETTERS = Pattern.compile("[A-Za-z]{2}");

  private Uf() {}

  /** The canonical UF of a value, or {@code INVALID_ARGUMENT} naming {@code fn} (C-NORM-9). */
  static String of(String fn, @Nullable String value) {
    return of(fn, value, "C-NORM-9");
  }

  /**
   * As {@link #of(String, String)}, but the error names {@code rule}, for a domain with its own UF
   * rule.
   */
  static String of(String fn, @Nullable String value, String rule) {
    String code = value == null ? "" : Normalise.trim(value);
    String uf = code.toUpperCase(Locale.ROOT);
    if (!TWO_LETTERS.matcher(code).matches() || !CODES.contains(uf)) {
      throw BrasilInterfaceException.badArgument(
          fn, "uf", rule, fn + ": uf is not one of the 27 codes");
    }
    return uf;
  }
}
