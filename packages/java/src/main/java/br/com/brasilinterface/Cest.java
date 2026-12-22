package br.com.brasilinterface;

import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** CEST, the tax substitution code: 7 digits, shown as SS.III.SS (cest.R1 to R3, R7, R8). */
public final class Cest {
  // C-NORM-3: the dot and the space are removed. Seven ASCII digits remain (R1, R2, R3).
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(". ", false, Pattern.compile("[0-9]{7}"), "cest.R1");
  private static final Pattern SYMBOL = Pattern.compile("[^\\p{L}\\p{N}]");
  private static final String MASK = "dd.ddd.dd";

  private Cest() {}

  /**
   * Formats the 7 digits as {@code SS.III.SS} (cest.R7). Does not check the segment list or the
   * items in force (C-SIG-2).
   */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, canonical("cest.format", value));
  }

  /**
   * The 7-digit canonical form (cest.R8). Does not check the segment list or the items in force.
   */
  public static String parse(@Nullable String value) {
    return canonical("cest.parse", value);
  }

  /** The canonical form, or {@code invalid_input} naming the rule the value fails. */
  private static String canonical(String fn, @Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .orElseThrow(
            () ->
                new BrasilInterfaceException(
                    ErrorKind.INVALID_INPUT, fn, failedRule(value), fn + ": wrong shape"));
  }

  /** Names cest.R3 for a symbol, else cest.R1 for a letter, a wrong length or a missing value. */
  private static String failedRule(@Nullable String value) {
    String bare = Normalise.bounded(value).orElse("").replaceAll("[. ]", "");
    return SYMBOL.matcher(bare).find() ? "cest.R3" : "cest.R1";
  }
}
