package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** CNH, the driver's licence number (cnh.R1 to cnh.R7, cnh.R10, cnh.R11). Test data only. */
public final class Cnh {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(
          " ",
          false,
          Pattern.compile("[0-9]{11}"),
          "cnh.R1",
          new Normalise.Steps("cnh.R3", "cnh.R2", "cnh.R1", Normalise.DIGIT));
  private static final int[] W1 = {9, 8, 7, 6, 5, 4, 3, 2, 1};
  private static final int[] W2 = {1, 2, 3, 4, 5, 6, 7, 8, 9};

  private Cnh() {}

  /** Whether the value is a valid CNH (cnh.R1 to cnh.R7). Never throws for a bad value. */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).filter(Cnh::valid).isPresent();
  }

  /** The canonical 11-digit form (cnh.R10). Checks the shape only. */
  public static String parse(@Nullable String value) {
    return Normalise.require("cnh.parse", value, SHAPE);
  }

  /** A random valid CNH in canonical form. Test data only: it can belong to a real person. */
  public static String generate() {
    String s;
    do {
      s = build();
    } while (Digits.allSame(s));
    return s;
  }

  /** Both check digits match (R4, R5). The all-same rule (R6) is applied in {@link #valid}. */
  private static boolean valid(String s) {
    return !Digits.allSame(s) && checkDigitsOk(s);
  }

  private static boolean checkDigitsOk(String s) {
    return checkDigits(s.substring(0, 9)).equals(s.substring(9));
  }

  /**
   * Nine random base digits plus both check digits. May be all the same; the caller rejects that.
   */
  private static String build() {
    String base = Digits.random(9, Digits.DIGITS);
    return base + checkDigits(base);
  }

  /** The two check digits for a nine-digit base (R4, R5), as two characters. */
  private static String checkDigits(String base) {
    int r1 = Digits.weightedSum(base, 0, W1) % 11;
    int dv1 = r1 == 10 ? 0 : r1;
    int dsc = r1 == 10 ? 2 : 0;
    int x2 = Digits.weightedSum(base, 0, W2) % 11 - dsc;
    if (x2 < 0) {
      x2 += 11;
    }
    int dv2 = x2 >= 10 ? 0 : x2;
    return String.valueOf(dv1) + dv2;
  }
}
