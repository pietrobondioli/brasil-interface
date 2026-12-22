package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** CNO: 12 digits, shown XX.XXX.XXXXX/XX (cno.R1 to R5). */
public final class Cno {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape("./- ", false, Pattern.compile("[0-9]{12}"), "cno.R1");
  private static final String MASK = "dd.ddd.ddddd/dd";
  private static final int[] WEIGHTS = {7, 4, 1, 8, 5, 2, 1, 6, 3, 7, 4};

  private Cno() {}

  /** Whether the value has the shape and check digit of a CNO (cno.R1 to R3). Never throws. */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).filter(Cno::checkDigitOk).isPresent();
  }

  /** Formats as {@code XX.XXX.XXXXX/XX} (cno.R1, R2, R4). Checks the shape only. */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, canonical("cno.format", value));
  }

  /** The 12-digit canonical form (cno.R1, R2, R5). Checks the shape only. */
  public static String parse(@Nullable String value) {
    return canonical("cno.parse", value);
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
    return bare.matches("[0-9]*") ? "cno.R1" : "cno.R2";
  }

  /** The check digit (cno.R3): the tens and units digits of the weighted sum, added, mod 10. */
  private static boolean checkDigitOk(String s) {
    int sum = Digits.weightedSum(s, 0, WEIGHTS);
    int t = sum / 10 % 10 + sum % 10;
    return Digits.value(s.charAt(11)) == (10 - t % 10) % 10;
  }
}
