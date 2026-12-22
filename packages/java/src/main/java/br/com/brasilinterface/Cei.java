package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** CEI: 12 digits, shown XX.XXX.XXXXX/XX (cei.R1 to R5). */
public final class Cei {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape("./- ", false, Pattern.compile("[0-9]{12}"), "cei.R1");
  private static final String MASK = "dd.ddd.ddddd/dd";
  private static final int[] WEIGHTS = {7, 4, 1, 8, 5, 2, 1, 6, 3, 7, 4};

  private Cei() {}

  /** Whether the value has the shape and check digit of a CEI (cei.R1 to R3). Never throws. */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).filter(Cei::checkDigitOk).isPresent();
  }

  /** Formats as {@code XX.XXX.XXXXX/XX} (cei.R1, R2, R4). Checks the shape only. */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, canonical("cei.format", value));
  }

  /** The 12-digit canonical form (cei.R1, R2, R5). Checks the shape only. */
  public static String parse(@Nullable String value) {
    return canonical("cei.parse", value);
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
    return bare.matches("[0-9]*") ? "cei.R1" : "cei.R2";
  }

  /** The check digit (cei.R3): the tens and units digits of the weighted sum, added, mod 10. */
  private static boolean checkDigitOk(String s) {
    int sum = Digits.weightedSum(s, 0, WEIGHTS);
    int t = sum / 10 % 10 + sum % 10;
    return Digits.value(s.charAt(11)) == (10 - t % 10) % 10;
  }
}
