package br.com.brasilinterface;

import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/**
 * A CBO 2002 occupation code, six digits or {@code NNNN-NN}, looked up in the MTE list (cbo.R1 to
 * R3).
 */
public final class Cbo {
  /** The printed form {@code NNNN-NN} has its hyphen here (cbo.R2, DEC-122). */
  private static final int HYPHEN_AT = 4;

  private static final Pattern SIX_DIGITS = Pattern.compile("[0-9]{6}");

  /** One ASCII letter or digit (C-NORM-3): anything else is a symbol (cbo.R2). */
  private static final Pattern LETTER_OR_NUMBER = Pattern.compile("[0-9A-Za-z]");

  private static final List<CboInfo> ROWS =
      Rows.of(CboCboData.ROWS).stream().map(Cbo::toInfo).toList();

  private Cbo() {}

  /** One occupation of the list. {@code title} is as the MTE prints it. */
  public record CboInfo(String code, String title) {}

  private static CboInfo toInfo(String[] c) {
    return new CboInfo(c[0], c[1]);
  }

  /**
   * Whether the value is one of the 2,694 codes of the CBO 2002 list. Never throws for a bad value.
   */
  public static boolean isValid(@Nullable String value) {
    return get(value).isPresent();
  }

  /** Formats as {@code NNNN-NN}. Checks the shape only. */
  public static String format(@Nullable String value) {
    String s = canonical("cbo.format", value);
    return s.substring(0, HYPHEN_AT) + "-" + s.substring(HYPHEN_AT);
  }

  /** The six digits, with no hyphen. Checks the shape only. */
  public static String parse(@Nullable String value) {
    return canonical("cbo.parse", value);
  }

  /** The record of a code in the list, or empty when the code is absent or malformed (C-NULL-1). */
  public static Optional<CboInfo> get(@Nullable String value) {
    return digits(value)
        .flatMap(code -> ROWS.stream().filter(r -> code.equals(r.code())).findFirst());
  }

  /** The six digits, or empty when the value breaks a rule. The hyphen counts only at index 4. */
  private static Optional<String> digits(@Nullable String value) {
    return Normalise.bounded(value)
        .map(s -> s.replace(" ", ""))
        .filter(Cbo::noSymbol)
        .map(s -> s.replace("-", ""))
        .filter(SIX_DIGITS.asMatchPredicate());
  }

  private static String canonical(String fn, @Nullable String value) {
    return digits(value)
        .orElseThrow(
            () ->
                new BrasilInterfaceException(
                    ErrorKind.INVALID_INPUT, fn, failedRule(value), fn + ": wrong shape"));
  }

  /** The rule a value fails: R2 for a symbol (neither a letter nor a number), else R1. */
  private static String failedRule(@Nullable String value) {
    String s = Normalise.bounded(value).orElse("").replace(" ", "");
    return noSymbol(s) ? "cbo.R1" : "cbo.R2";
  }

  /** Whether every code point is a letter, a number or the hyphen at index 4. */
  private static boolean noSymbol(String s) {
    int[] cps = s.codePoints().toArray();
    for (int i = 0; i < cps.length; i++) {
      boolean ok = cps[i] == '-' ? i == HYPHEN_AT : letterOrNumber(cps[i]);
      if (!ok) {
        return false;
      }
    }
    return true;
  }

  private static boolean letterOrNumber(int cp) {
    return LETTER_OR_NUMBER.matcher(new String(Character.toChars(cp))).matches();
  }
}
