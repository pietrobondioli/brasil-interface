package br.com.brasilinterface;

import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** NBS, the national services code: 9 digits, the first 1, shown N.NNNN.NN.NN (nbs.R1 to R4). */
public final class Nbs {
  // C-NORM-3: the dot and the space are removed. Nine digits, the first of them 1 (R1, R4).
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(". ", false, Pattern.compile("1[0-9]{8}"), "nbs.R4");
  private static final String MASK = "d.dddd.dd.dd";
  private static final List<NbsInfo> ROWS = rows(NbsCodesData.ROWS);

  private Nbs() {}

  /** The record of an NBS code: the nine-digit code and the title printed on its row (nbs.R3). */
  public record NbsInfo(String code, String title) {}

  /** Whether the value is one of the 915 codes of the table (nbs.R2). Never throws. */
  public static boolean isValid(@Nullable String value) {
    return get(value).isPresent();
  }

  /**
   * The record of a code, or empty when the value is not one of the 915 codes (C-NULL-1). Never
   * throws.
   */
  public static Optional<NbsInfo> get(@Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .flatMap(s -> ROWS.stream().filter(r -> r.code().equals(s)).findFirst());
  }

  /** Formats as {@code N.NNNN.NN.NN} (nbs.R4). Checks the shape only. */
  public static String format(@Nullable String value) {
    return Digits.mask(MASK, Normalise.require("nbs.format", value, SHAPE));
  }

  /** The nine-digit canonical form (nbs.R4). Does not check the table. */
  public static String parse(@Nullable String value) {
    return Normalise.require("nbs.parse", value, SHAPE);
  }

  private static List<NbsInfo> rows(List<String> blocks) {
    return Rows.of(blocks).stream().map(c -> new NbsInfo(c[0], c[1])).toList();
  }
}
