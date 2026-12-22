package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** NFS-e access key: 50 characters, 49 of them and a check digit (nfseKey.R1 to R11). */
public final class NfseKey {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(
          " ",
          true,
          Pattern.compile("[0-9]{9}[A-Z0-9]{12}[0-9]{19}[A-Z0-9]{9}[0-9]"),
          "nfseKey.R4");
  private static final Pattern SYMBOL = Pattern.compile("[^\\p{L}\\p{N}]");
  private static final Pattern NOT_ALPHANUMERIC = Pattern.compile("[^0-9A-Za-z]");
  private static final Pattern CPF_DIGITS = Pattern.compile("[0-9]{11}");

  private NfseKey() {}

  /** The fields of a valid NFS-e access key (nfseKey.R9, R10). */
  public record NfseKeyInfo(
      String municipalityCode,
      String environment,
      String federalIdKind,
      String federalId,
      String number,
      String yearMonth,
      String series,
      String randomCode,
      String checkDigit) {}

  /** Whether the value is an NFS-e access key (nfseKey.R1 to R8). Never throws for a bad value. */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).filter(NfseKey::valid).isPresent();
  }

  /** The 50-character canonical form (nfseKey.R11). Checks the shape and the federal id only. */
  public static String parse(@Nullable String value) {
    return shapeOrThrow("nfseKey.parse", value);
  }

  /** The fields of a valid NFS-e access key (nfseKey.R9, R10). Throws for an invalid value. */
  public static NfseKeyInfo getInfo(@Nullable String value) {
    String s = shapeOrThrow("nfseKey.getInfo", value);
    if (!checkDigitOk(s)) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_CHECK_DIGIT,
          "nfseKey.getInfo",
          "nfseKey.R8",
          "nfseKey.getInfo: check digit does not match");
    }
    return new NfseKeyInfo(
        s.substring(0, 7),
        s.substring(7, 8),
        s.substring(8, 9),
        s.substring(9, 23),
        s.substring(23, 36),
        "20" + s.substring(36, 38) + "-" + s.substring(38, 40),
        s.substring(40, 45),
        s.substring(45, 49),
        s.substring(49));
  }

  /**
   * The canonical form (shape R1 to R4, federal id R5), or {@code invalid_input} naming the rule.
   */
  private static String shapeOrThrow(String fn, @Nullable String value) {
    String s =
        Normalise.canonical(value, SHAPE)
            .orElseThrow(
                () ->
                    new BrasilInterfaceException(
                        ErrorKind.INVALID_INPUT, fn, failedRule(value), fn + ": wrong shape"));
    if (!federalIdOk(s)) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT,
          fn,
          "nfseKey.R5",
          fn + ": the federal identifier has the wrong shape");
    }
    return s;
  }

  /**
   * The first rule a value fails: a character that is neither a letter nor a digit (R2), then a
   * character outside ASCII letters and digits or a wrong layout at 50 characters (R4), else the
   * length (R1).
   */
  private static String failedRule(@Nullable String value) {
    String bare = Normalise.bounded(value).orElse("").replace(" ", "");
    if (SYMBOL.matcher(bare).find()) {
      return "nfseKey.R2";
    }
    if (NOT_ALPHANUMERIC.matcher(bare).find() || bare.length() == 50) {
      return "nfseKey.R4";
    }
    return "nfseKey.R1";
  }

  /**
   * The federal identifier (nfseKey.R5): position 9 is 1 (CPF) or 2 (CNPJ). A CPF has 000 at
   * positions 10-12 and digits at 13-23. A CNPJ needs nothing more: the shape already checks it.
   */
  private static boolean federalIdOk(String s) {
    char kind = s.charAt(8);
    return kind == '2'
        || (kind == '1'
            && s.startsWith("000", 9)
            && CPF_DIGITS.matcher(s.substring(12, 23)).matches());
  }

  /** The check digit (nfseKey.R8): position 50 against the mod 11 of the first 49 characters. */
  private static boolean checkDigitOk(String s) {
    return Digits.value(s.charAt(49)) == Digits.keyCheckDigit(s.substring(0, 49));
  }

  /** A shape-valid key with a right federal id and check digit. */
  private static boolean valid(String s) {
    return federalIdOk(s) && checkDigitOk(s);
  }
}
