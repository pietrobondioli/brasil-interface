package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** CAEPF: 14 digits, shown XXX.XXX.XXX/XXX-XX (caepf.R1 to R8). */
public final class Caepf {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape("./- ", false, Pattern.compile("[0-9]{14}"), "caepf.R1");
  private static final String MASK = "ddd.ddd.ddd/ddd-dd";
  private static final int[] W1 = {6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9};
  private static final int[] W2 = {5, 6, 7, 8, 9, 2, 3, 4, 5, 6, 7, 8, 9};

  private Caepf() {}

  /** Whether the value has the shape and check digits of a CAEPF (caepf.R1 to R6). Never throws. */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).filter(Caepf::checkDigitsOk).isPresent();
  }

  /** Formats as {@code XXX.XXX.XXX/XXX-XX} (caepf.R1, R2, R7). Checks the shape only. */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, canonical("caepf.format", value));
  }

  /** The 14-digit canonical form (caepf.R1, R2, R8). Checks the shape only. */
  public static String parse(@Nullable String value) {
    return canonical("caepf.parse", value);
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
   * The first rule a value fails: a character that is not an ASCII digit or separator (R2), else
   * the length (R1).
   */
  private static String failedRule(@Nullable String value) {
    String bare = Normalise.bounded(value).orElse("").replaceAll("[./ -]", "");
    return bare.matches("[0-9]*") ? "caepf.R1" : "caepf.R2";
  }

  /** The two check digits (caepf.R4 to R6): positions 13-14 are (dv1 × 10 + dv2 + 12) mod 100. */
  private static boolean checkDigitsOk(String s) {
    int dv1 = checkDigit(Digits.weightedSum(s, 0, W1));
    int dv2 = checkDigit(Digits.weightedSum(s.substring(0, 12) + dv1, 0, W2));
    int expected = (dv1 * 10 + dv2 + 12) % 100;
    return Digits.value(s.charAt(12)) * 10 + Digits.value(s.charAt(13)) == expected;
  }

  /** Mod 11, where remainder 10 gives 0 (caepf.R4, R5). */
  private static int checkDigit(int sum) {
    int r = sum % 11;
    return r == 10 ? 0 : r;
  }
}
