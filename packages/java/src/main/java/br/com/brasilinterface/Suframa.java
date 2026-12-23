package br.com.brasilinterface;

import java.util.Locale;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * SUFRAMA registration: 8 or 9 digits, the 9th a check digit (suframa.R1 to R5). Test data only for
 * {@link #generate()}.
 */
public final class Suframa {
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape("", false, Pattern.compile("[0-9]{8,9}"), "suframa.R1");
  private static final Pattern SYMBOL = Pattern.compile("[^\\p{L}\\p{N}]");
  private static final int[] WEIGHTS = {9, 8, 7, 6, 5, 4, 3, 2};

  private Suframa() {}

  /**
   * Whether the value is a SUFRAMA registration: 8 or 9 digits, no {@code 00} prefix (suframa.R4),
   * and the check digit right (suframa.R5). Never throws for a bad value.
   */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).map(Suframa::nine).filter(Suframa::valid).isPresent();
  }

  /** The 9-digit canonical form (suframa.R3). Checks the shape only. */
  public static String format(@Nullable String value) {
    return shaped("suframa.format", value);
  }

  /** The same result as {@link #format(String)}: the sources give no mask. */
  public static String parse(@Nullable String value) {
    return shaped("suframa.parse", value);
  }

  /** A random valid SUFRAMA registration. Test data only. */
  public static String generate() {
    String body =
        String.format(Locale.ROOT, "%02d", Digits.randomIndex(99) + 1)
            + Digits.random(6, Digits.DIGITS);
    return body + checkDigit(body);
  }

  /** The 9-digit form; a {@code 00} prefix is {@code invalid_input} naming suframa.R4 (C-SIG-2). */
  private static String shaped(String fn, @Nullable String value) {
    String n = nine(canonical(fn, value));
    if (n.startsWith("00")) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT, fn, "suframa.R4", fn + ": starts with 00");
    }
    return n;
  }

  /** The canonical form, or {@code invalid_input} naming the rule the value breaks. */
  private static String canonical(String fn, @Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .orElseThrow(
            () ->
                new BrasilInterfaceException(
                    ErrorKind.INVALID_INPUT, fn, failedRule(value), fn + ": wrong shape"));
  }

  /** The rule a wrong shape breaks: R2 for a symbol that is not a letter or digit, else R1. */
  private static String failedRule(@Nullable String value) {
    boolean symbol = Normalise.bounded(value).filter(s -> SYMBOL.matcher(s).find()).isPresent();
    return symbol ? "suframa.R2" : "suframa.R1";
  }

  /** The 9-digit form: an 8-digit value gets one {@code 0} on the left (suframa.R3). */
  private static String nine(String digits) {
    return digits.length() == 8 ? "0" + digits : digits;
  }

  /** The 9th digit is right and the 9-digit form has no {@code 00} prefix. */
  private static boolean valid(String v) {
    return !v.startsWith("00") && Digits.value(v.charAt(8)) == checkDigit(v.substring(0, 8));
  }

  /** The check digit of the first 8 digits (suframa.R5). */
  private static int checkDigit(String body) {
    return Digits.mod11(Digits.weightedSum(body, 0, WEIGHTS));
  }
}
