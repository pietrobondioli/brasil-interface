package br.com.brasilinterface;

import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** RENAVAM, the vehicle registry number (renavam.R1 to renavam.R8). Test data only. */
public final class Renavam {
  // A 9-digit historical code is padded to 11 (renavam.R3). Any other length is invalid (R4).
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(" ", false, Pattern.compile("[0-9]{9}|[0-9]{11}"), "renavam.R1");
  private static final int[] W = {3, 2, 9, 8, 7, 6, 5, 4, 3, 2};

  private Renavam() {}

  /**
   * Whether the value is a valid RENAVAM (renavam.R1 to renavam.R7). Never throws for a bad value.
   */
  public static boolean isValid(@Nullable String value) {
    return canonical(value).filter(Renavam::checkDigitOk).isPresent();
  }

  /** A random valid RENAVAM, 11 digits. Test data only. */
  public static String generate() {
    String base = Digits.random(10, Digits.DIGITS);
    return base + checkDigit(base);
  }

  private static Optional<String> canonical(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).map(s -> s.length() == 9 ? "00" + s : s);
  }

  private static boolean checkDigitOk(String s) {
    return checkDigit(s.substring(0, 10)) == Digits.value(s.charAt(10));
  }

  /** The check digit (R5, R6): remainder of the sum times 10 mod 11, with 10 giving 0. */
  private static int checkDigit(String base) {
    int r = Digits.weightedSum(base, 0, W) * 10 % 11;
    return r == 10 ? 0 : r;
  }
}
