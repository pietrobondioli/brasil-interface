package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** NF-e access key: 44 characters, 43 of them and a check digit (nfeKey.R1 to R9). */
public final class NfeKey {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(" ", true, Pattern.compile("[0-9]{6}[A-Z0-9]{12}[0-9]{26}"), "nfeKey.R4");
  private static final Pattern SYMBOL = Pattern.compile("[^\\p{L}\\p{N}]");
  private static final Pattern NOT_ALPHANUMERIC = Pattern.compile("[^0-9A-Za-z]");
  private static final String MASK = "dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd dddd";

  private NfeKey() {}

  /** The fields of a valid NF-e access key (nfeKey.R6, R7). */
  public record NfeKeyInfo(
      String uf,
      String yearMonth,
      String issuer,
      String model,
      String series,
      String number,
      String emissionType,
      String numericCode,
      String checkDigit) {}

  /** Whether the value is an NF-e access key (nfeKey.R1 to R5). Never throws for a bad value. */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).filter(NfeKey::checkDigitOk).isPresent();
  }

  /** Formats in groups of four separated by a space (nfeKey.R8). Checks the shape only. */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, canonical("nfeKey.format", value));
  }

  /** The 44-character canonical form (nfeKey.R9). Checks the shape only. */
  public static String parse(@Nullable String value) {
    return canonical("nfeKey.parse", value);
  }

  /** The fields of a valid NF-e access key (nfeKey.R6, R7). Throws for an invalid value. */
  public static NfeKeyInfo getInfo(@Nullable String value) {
    String s = canonical("nfeKey.getInfo", value);
    if (!checkDigitOk(s)) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_CHECK_DIGIT,
          "nfeKey.getInfo",
          "nfeKey.R5",
          "nfeKey.getInfo: check digit does not match");
    }
    return new NfeKeyInfo(
        s.substring(0, 2),
        "20" + s.substring(2, 4) + "-" + s.substring(4, 6),
        s.substring(6, 20),
        s.substring(20, 22),
        s.substring(22, 25),
        s.substring(25, 34),
        s.substring(34, 35),
        s.substring(35, 43),
        s.substring(43));
  }

  /** The canonical form, or {@code invalid_input} naming the rule the value fails. */
  private static String canonical(String fn, @Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .orElseThrow(
            () ->
                new BrasilInterfaceException(
                    ErrorKind.INVALID_INPUT, fn, failedRule(value), fn + ": wrong shape"));
  }

  /**
   * The first rule a value fails: a character that is neither a letter nor a digit (R2), then a
   * character outside ASCII letters and digits or a wrong layout at 44 characters (R4), else the
   * length (R1).
   */
  private static String failedRule(@Nullable String value) {
    String bare = Normalise.bounded(value).orElse("").replace(" ", "");
    if (SYMBOL.matcher(bare).find()) {
      return "nfeKey.R2";
    }
    if (NOT_ALPHANUMERIC.matcher(bare).find() || bare.length() == 44) {
      return "nfeKey.R4";
    }
    return "nfeKey.R1";
  }

  /** The check digit (nfeKey.R5): position 44 against the mod 11 of the first 43 characters. */
  private static boolean checkDigitOk(String s) {
    return Digits.value(s.charAt(43)) == Digits.keyCheckDigit(s.substring(0, 43));
  }
}
