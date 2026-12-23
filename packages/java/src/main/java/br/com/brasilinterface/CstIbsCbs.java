package br.com.brasilinterface;

import java.util.List;
import java.util.Optional;
import java.util.regex.Pattern;
import org.jspecify.annotations.Nullable;

/** CST IBS/CBS, the tax situation code of an IBS or CBS operation: 3 digits (cstIbsCbs.R1-R3). */
public final class CstIbsCbs {
  // C-NORM-3: the space is the only separator. A dot, a hyphen or a letter is never a digit (R1).
  private static final Normalise.Shape SHAPE =
      new Normalise.Shape(" ", false, Pattern.compile("[0-9]{3}"), "cstIbsCbs.R1");
  private static final List<CstIbsCbsInfo> ROWS = rows(CstIbsCbsCstIbsCbsData.ROWS);

  private CstIbsCbs() {}

  /**
   * The record of a CST IBS/CBS code: the three-digit code, the description and the validity dates,
   * validUntil empty while in force (cstIbsCbs.R2, DEC-245).
   */
  public record CstIbsCbsInfo(
      String code, String description, String validFrom, Optional<String> validUntil) {}

  /**
   * Whether the value is one of the 18 codes of the table, after the shape check (cstIbsCbs.R2).
   * Never throws for a bad value.
   */
  public static boolean isValid(@Nullable String value) {
    return get(value).isPresent();
  }

  /**
   * The record of a code, or empty when the value is not one of the 18 codes (C-NULL-1). Never
   * throws.
   */
  public static Optional<CstIbsCbsInfo> get(@Nullable String value) {
    return Normalise.canonical(value, SHAPE)
        .flatMap(s -> ROWS.stream().filter(r -> r.code().equals(s)).findFirst());
  }

  /** A cell of the table: empty when the cell is blank. */
  private static Optional<String> optional(String cell) {
    return Optional.of(cell).filter(s -> !s.isEmpty());
  }

  private static List<CstIbsCbsInfo> rows(List<String> blocks) {
    return Rows.of(blocks).stream()
        .map(c -> new CstIbsCbsInfo(c[0], c[1], c[2], optional(c[3])))
        .toList();
  }
}
