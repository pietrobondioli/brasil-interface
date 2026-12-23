package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** The GTIN: 8, 12, 13 or 14 digits with a mod-10 check digit (gtin.R1 to R5). */
public final class Gtin {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(" ", false, Pattern.compile("[0-9]{8}|[0-9]{12,14}"), "gtin.R1");

  private Gtin() {}

  /** The parts of a GTIN: the type by length, the canonical digits and the check digit (R5). */
  public record GtinInfo(String type, String value, String checkDigit) {}

  /**
   * Whether the value is a GTIN with the right check digit (gtin.R1 to R4). Never throws for a bad
   * value.
   */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).filter(Gtin::checkOk).isPresent();
  }

  /**
   * The parts of a valid GTIN. Throws {@code INVALID_CHECK_DIGIT} when the length is right and the
   * check digit is wrong (gtin.R3). A wrong length throws {@code INVALID_INPUT} (gtin.R1).
   */
  public static GtinInfo getInfo(@Nullable String value) {
    String s = Normalise.require("gtin.getInfo", value, SHAPE);
    if (!checkOk(s)) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_CHECK_DIGIT,
          "gtin.getInfo",
          "gtin.R3",
          "gtin.getInfo: wrong check digit");
    }
    return new GtinInfo("GTIN-" + s.length(), s, s.substring(s.length() - 1));
  }

  private static boolean checkOk(String s) {
    String data = s.substring(0, s.length() - 1);
    return checkDigit(data) == Digits.value(s.charAt(s.length() - 1));
  }

  /**
   * The check digit of the data digits: weights 3 and 1 counting from the right, the digit next to
   * the check digit first, then (10 - S mod 10) mod 10, so a zero sum gives 0 (gtin.R2, R3).
   */
  private static int checkDigit(String data) {
    int sum = 0;
    for (int i = 0; i < data.length(); i++) {
      int weight = (data.length() - i) % 2 == 1 ? 3 : 1;
      sum += Digits.value(data.charAt(i)) * weight;
    }
    return (10 - sum % 10) % 10;
  }
}
