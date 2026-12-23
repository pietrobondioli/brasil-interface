package br.com.brasilinterface;

import java.util.Set;
import java.util.regex.Pattern;
import java.util.stream.Collectors;
import org.jspecify.annotations.Nullable;

/** NCM, the Mercosur item code: 8 digits, shown as NNNN.NN.NN (ncm.R1 to R3). */
public final class Ncm {
  // C-NORM-3: the dot and the space are removed, anywhere. A letter or a symbol is invalid (R1).
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(". ", false, Pattern.compile("[0-9]{8}"), "ncm.R1");
  private static final String MASK = "dddd.dd.dd";
  private static final Set<String> ITEMS =
      Rows.of(NcmNcmData.ROWS).stream()
          .map(c -> c[0].replace(".", ""))
          .collect(Collectors.toUnmodifiableSet());

  private Ncm() {}

  /**
   * Whether the value is one of the 10,516 items of the table, after the shape check (ncm.R2).
   * Never throws for a bad value.
   */
  public static boolean isValid(@Nullable String value) {
    return Normalise.canonical(value, SHAPE).filter(ITEMS::contains).isPresent();
  }

  /** Formats as NNNN.NN.NN (ncm.R3). Checks the shape only, not the table. */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, Normalise.require("ncm.format", value, SHAPE));
  }

  /** The 8-digit canonical form (ncm.R3). Does not check the table. */
  public static String parse(@Nullable String value) {
    return Normalise.require("ncm.parse", value, SHAPE);
  }
}
