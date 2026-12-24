package br.com.brasilinterface;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.regex.Pattern;
import java.util.stream.Collectors;
import org.jspecify.annotations.Nullable;

/** NCM, the Mercosur item code: 8 digits, shown as NNNN.NN.NN (ncm.R1 to R3). */
public final class Ncm {
  private static final List<Integer> PRINTED_DOTS = List.of(4, 7);
  // C-NORM-3: the space is removed anywhere; a dot counts only where it is printed (ncm.R3). A
  // letter or a symbol is invalid (R1).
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
    return !dotOutOfPlace(value)
        && Normalise.canonical(value, SHAPE).filter(ITEMS::contains).isPresent();
  }

  /** Formats as NNNN.NN.NN (ncm.R3). Checks the shape only, not the table. */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, checked("ncm.format", value));
  }

  /** The 8-digit canonical form (ncm.R3). Does not check the table. */
  public static String parse(@Nullable String value) {
    return checked("ncm.parse", value);
  }

  /** The canonical form, or invalid_input under ncm.R3 when a dot is out of place (DEC-244). */
  private static String checked(String fn, @Nullable String value) {
    if (dotOutOfPlace(value)) {
      throw new BrasilInterfaceException(
          ErrorKind.INVALID_INPUT, fn, "ncm.R3", fn + ": a dot is not in NNNN.NN.NN");
    }
    return Normalise.require(fn, value, SHAPE);
  }

  /**
   * A dot counts only in the printed form NNNN.NN.NN, and only on a complete code: eight digits
   * once the spaces and dots are removed (DEC-244). Any other value is judged by R1. Never throws.
   */
  private static boolean dotOutOfPlace(@Nullable String value) {
    return Normalise.bounded(value)
        .map(
            text -> {
              String chars = text.replace(" ", "");
              List<Integer> dots = new ArrayList<>();
              for (int i = 0; i < chars.length(); i++) {
                if (chars.charAt(i) == '.') {
                  dots.add(i);
                }
              }
              return Normalise.canonical(value, SHAPE).isPresent()
                  && !dots.isEmpty()
                  && !dots.equals(PRINTED_DOTS);
            })
        .orElse(false);
  }
}
