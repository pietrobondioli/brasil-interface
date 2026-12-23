package br.com.brasilinterface;

import java.util.Locale;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * Codigo Nacional de Matricula (CNM), 16 digits shown {@code CCCCCC.L.NNNNNNN-DD} (certidao.R1 to
 * R4). It has no isValid: it is on hold (DEC-2).
 */
public final class Certidao {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape("", false, Pattern.compile("[0-9]{16}"), "certidao.R1");
  private static final Pattern SYMBOL = Pattern.compile("[^\\p{L}\\p{N}]");
  private static final String MASK = "dddddd.d.ddddddd-dd";

  private Certidao() {}

  /** The four fields of a CNM (certidao.R8). */
  public record CertidaoInfo(String cns, String book, String number, String checkDigits) {}

  /**
   * Formats as {@code CCCCCC.L.NNNNNNN-DD} (certidao.R1, R2, R3). Does not check the check digits.
   */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, cnm("certidao.format", value));
  }

  /** The 16 digits without the mask (certidao.R1, R2, R3). Does not check the check digits. */
  public static String parse(@Nullable String value) {
    return cnm("certidao.parse", value);
  }

  /**
   * The four fields of a valid CNM. Throws {@code invalid_input} for a wrong shape or book, and
   * {@code invalid_check_digit} when DD is not the value certidao.R4 gives.
   */
  public static CertidaoInfo getInfo(@Nullable String value) {
    String s = cnm("certidao.getInfo", value);
    if (!checkDigits(s.substring(0, 14)).equals(s.substring(14))) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_CHECK_DIGIT,
          "certidao.getInfo",
          "certidao.R4",
          "certidao.getInfo: wrong check digits");
    }
    return new CertidaoInfo(
        s.substring(0, 6), s.substring(6, 7), s.substring(7, 14), s.substring(14));
  }

  /** The 16 digits, with the book (certidao.R3) checked. Throws {@code invalid_input}. */
  private static String cnm(String fn, @Nullable String value) {
    String text = unmask(value);
    String s =
        Normalise.canonical(text, SHAPE)
            .orElseThrow(
                () ->
                    new BrasilInterfaceException(
                        ErrorKind.INVALID_INPUT, fn, failedRule(text), fn + ": wrong shape"));
    if (s.charAt(6) != '2' && s.charAt(6) != '3') {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT, fn, "certidao.R3", fn + ": the book is not 2 or 3");
    }
    return s;
  }

  /**
   * The value without its three separators when it is exactly the masked form (DEC-292). Otherwise
   * the value itself, so a separator in any other place still fails.
   */
  private static @Nullable String unmask(@Nullable String value) {
    Optional<String> text = Normalise.bounded(value);
    if (text.isEmpty()) {
      return value;
    }
    int[] chars = text.get().codePoints().toArray();
    if (chars.length != MASK.length()) {
      return value;
    }
    StringBuilder out = new StringBuilder(16);
    for (int i = 0; i < chars.length; i++) {
      if (MASK.charAt(i) == 'd') {
        out.appendCodePoint(chars[i]);
      } else if (chars[i] != MASK.charAt(i)) {
        return value;
      }
    }
    return out.toString();
  }

  /** The rule a wrong shape breaks: R2 for a symbol that is not a letter or digit, else R1. */
  private static String failedRule(@Nullable String text) {
    boolean symbol = Normalise.bounded(text).filter(s -> SYMBOL.matcher(s).find()).isPresent();
    return symbol ? "certidao.R2" : "certidao.R1";
  }

  /** The check digits DD of the 14-digit number N: 98 - ((N * 100) mod 97), two digits (R4). */
  private static String checkDigits(String n14) {
    int r = 0;
    for (int i = 0; i < n14.length(); i++) {
      r = (r * 10 + Digits.value(n14.charAt(i))) % 97;
    }
    return String.format(Locale.ROOT, "%02d", 98 - r * 3 % 97);
  }
}
