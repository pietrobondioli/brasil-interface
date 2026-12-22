package br.com.brasilinterface;

import java.util.Arrays;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** The Brazilian health card number (CNS): 15 digits, definitive or provisional (cns.R1 to R7). */
public final class Cns {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(" ", false, Pattern.compile("[0-9]{15}"), "cns.R1");
  private static final int[] WEIGHTS = {15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1};

  private Cns() {}

  /**
   * Whether the value is a CNS with the right shape and check digits (cns.R1 to R7). Never throws
   * for a bad value.
   */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).filter(Cns::checksOk).isPresent();
  }

  /** The 15 canonical digits, with no mask (DEC-105). Checks the shape only. */
  public static String format(@Nullable String value) {
    return canonical("cns.format", value);
  }

  /** The 15-digit canonical form. Checks the shape only. */
  public static String parse(@Nullable String value) {
    return canonical("cns.parse", value);
  }

  private static String canonical(String fn, @Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .orElseThrow(
            () ->
                new BrasilInterfaceException(
                    ErrorKind.INVALID_INPUT, fn, failedRule(value), fn + ": wrong shape"));
  }

  /**
   * The rule a value fails: any character that is not a digit breaks cns.R2, else the length
   * (cns.R1).
   */
  private static String failedRule(@Nullable String value) {
    String bare = Normalise.bounded(value).orElse("").replace(" ", "");
    return bare.chars().anyMatch(c -> c < '0' || c > '9') ? "cns.R2" : "cns.R1";
  }

  /** The weighted sum of the first {@code n} digits, weights 15 down to 1 (R4, R7). */
  private static int weighted(String s, int n) {
    return Digits.weightedSum(s, 0, Arrays.copyOf(WEIGHTS, n));
  }

  private static boolean checksOk(String s) {
    char first = s.charAt(0);
    if (first == '1' || first == '2') {
      return definitiveOk(s);
    }
    if (first == '7' || first == '8' || first == '9') {
      return weighted(s, WEIGHTS.length) % 11 == 0;
    }
    return false;
  }

  /** A definitive number: the check digit, or the R5 case where the remainder is 1 (R4 to R6). */
  private static boolean definitiveOk(String s) {
    int total = weighted(s, 11);
    if (total % 11 == 1) {
      return s.startsWith("001", 11) && Digits.value(s.charAt(14)) == 11 - (total + 2) % 11;
    }
    return s.startsWith("000", 11) && Digits.value(s.charAt(14)) == Digits.mod11(total);
  }
}
