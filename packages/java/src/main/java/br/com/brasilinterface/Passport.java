package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** The Brazilian passport number: 2 letters, then 6 digits, no check digit (passport.R1 to R7). */
public final class Passport {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(" ", true, Pattern.compile("[A-Z]{2}[0-9]{6}"), "passport.R1");
  private static final Pattern TWO_LETTERS = Pattern.compile("[A-Za-z]{2}");
  private static final String LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";

  private Passport() {}

  /** Whether the value is a passport number with the right shape (passport.R1, R2, R6). */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).isPresent();
  }

  /** The canonical 8-character form, with no mask (passport.R5). Checks the shape only. */
  public static String format(@Nullable String value) {
    return canonical("passport.format", value);
  }

  /** The canonical 8-character form (passport.R5). Checks the shape only. */
  public static String parse(@Nullable String value) {
    return canonical("passport.parse", value);
  }

  /** A random passport number in canonical form. Test data only (passport.R7). */
  public static String generate() {
    return Digits.random(2, LETTERS) + Digits.random(6, Digits.DIGITS);
  }

  private static String canonical(String fn, @Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .orElseThrow(
            () ->
                new BrasilInterfaceException(
                    ErrorKind.INVALID_INPUT, fn, failedRule(value), fn + ": wrong shape"));
  }

  /** The rule a value fails: the first two characters must be letters (R2), else R1. */
  private static String failedRule(@Nullable String value) {
    String bare = Normalise.bounded(value).orElse("").replace(" ", "");
    return bare.length() < 2 || TWO_LETTERS.matcher(bare).lookingAt()
        ? "passport.R1"
        : "passport.R2";
  }
}
