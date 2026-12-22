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
    return Digits.mask(MASK, Normalise.require("iban.format", value, SHAPE));
  }

  /** The 29-character canonical form. Checks the shape only. */
  public static String parse(@Nullable String value) {
    return Normalise.require("iban.parse", value, SHAPE);
  }

  /**
   * The parts of a valid IBAN. Throws {@code INVALID_CHECK_DIGIT} for a wrong pair: iban.R3 when
   * the pair is out of range, iban.R4 otherwise.
   */
  public static IbanInfo getInfo(@Nullable String value) {
    String s = Normalise.require("iban.getInfo", value, SHAPE);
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
