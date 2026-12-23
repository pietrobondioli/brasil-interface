package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * The Brazilian IBAN: 29 characters, starting with BR, with two check digits (mod 97) (iban.R1 to
 * R7).
 */
public final class Iban {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(" ", true, Pattern.compile("BR[0-9]{25}[0-9A-Z]{2}"), "iban.R1");
  private static final String MASK = "dddd dddd dddd dddd dddd dddd dddd d";
  private static final int LENGTH = 29;

  private Iban() {}

  /** The parts of a valid IBAN: the ISPB, branch, account, account type and holder (R5 to R7). */
  public record IbanInfo(
      String ispb, String branch, String account, String accountType, String holder) {}

  /**
   * Whether the value is a Brazilian IBAN with the right check digits (iban.R1, R3, R4). Never
   * throws for a bad value.
   */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).filter(Iban::checkOk).isPresent();
  }

  /** Formats in groups of four, separated by a space. Checks the shape only. */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, require("iban.format", value));
  }

  /** The 29-character canonical form. Checks the shape only. */
  public static String parse(@Nullable String value) {
    return require("iban.parse", value);
  }

  /**
   * The parts of a valid IBAN. Throws {@code INVALID_CHECK_DIGIT} for a wrong pair: iban.R3 when
   * the pair is out of range, iban.R4 otherwise.
   */
  public static IbanInfo getInfo(@Nullable String value) {
    String s = require("iban.getInfo", value);
    if (!checkOk(s)) {
      String rule = pair(s) < 2 || pair(s) > 98 ? "iban.R3" : "iban.R4";
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_CHECK_DIGIT, "iban.getInfo", rule, "iban.getInfo: wrong check digits");
    }
    return new IbanInfo(
        s.substring(4, 12),
        s.substring(12, 17),
        s.substring(17, 27),
        s.substring(27, 28),
        s.substring(28));
  }

  /**
   * The canonical form, or {@code invalid_input} naming {@code fn} and the first rule it breaks.
   */
  private static String require(String fn, @Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .orElseThrow(
            () ->
                new BrasilInterfaceException(
                    ErrorKind.INVALID_INPUT,
                    fn,
                    brokenRule(Normalise.folded(value, SHAPE).orElse("")),
                    fn + ": value has the wrong shape"));
  }

  /**
   * The rule a wrong value breaks, in order: the length (R1), then each part (R2 to R9). Checked on
   * the folded value, so a symbol breaks the part it sits in.
   */
  private static String brokenRule(String s) {
    if (s.codePointCount(0, s.length()) != LENGTH) {
      return "iban.R1";
    }
    if (!s.startsWith("BR")) {
      return "iban.R2";
    }
    if (!s.substring(2, 4).matches("[0-9]{2}")) {
      return "iban.R3";
    }
    if (!s.substring(4, 12).matches("[0-9]{8}")) {
      return "iban.R5";
    }
    if (!s.substring(12, 17).matches("[0-9]{5}")) {
      return "iban.R6";
    }
    if (!s.substring(17, 27).matches("[0-9]{10}")) {
      return "iban.R7";
    }
    if (!s.substring(27, 28).matches("[0-9A-Z]")) {
      return "iban.R8";
    }
    return "iban.R9";
  }

  /** The check pair, positions 3 and 4, as a number (R3). */
  private static int pair(String s) {
    return Integer.parseInt(s.substring(2, 4));
  }

  /** The pair is 02 to 98 and the mod-97 check is 1 (R3, R4). */
  private static boolean checkOk(String s) {
    int p = pair(s);
    return p >= 2 && p <= 98 && mod97(s) == 1;
  }

  /** The number mod 97 of the value moved to the end, each letter as A=10 to Z=35 (R4). */
  private static int mod97(String s) {
    String rotated = s.substring(4) + "BR" + s.substring(2, 4);
    int r = 0;
    for (int i = 0; i < rotated.length(); i++) {
      char c = rotated.charAt(i);
      r = c >= 'A' ? (r * 100 + c - 'A' + 10) % 97 : (r * 10 + Digits.value(c)) % 97;
    }
    return r;
  }
}
